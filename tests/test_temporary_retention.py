"""Automatic scratch retention, active-work protection and real write headroom."""
import hashlib
import json
import os
from pathlib import Path
import time

import pytest

from src import imageConverterTemporary as temporary
from src.iCCModules import imageCompositeConverterStorage as storage


def stale(path, data=b'disposable'):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    old = time.time() - temporary.STALE_SECONDS - 60
    os.utime(path, (old, old))
    os.utime(path.parent, (old, old))


def test_cleanup_keeps_current_reports_history_originals_and_manual_templates(tmp_path):
    manual = tmp_path / '.tmp/manual-tests'
    old = manual / '20261230-100000-aaaaaaaa'
    current = manual / '20261230-110000-bbbbbbbb'
    old.mkdir(parents=True)
    current.mkdir()
    (old / 'old.log').write_bytes(b'completed log')
    (current / 'current.log').write_bytes(b'latest log')
    (manual / 'latest-rest.json').write_text(json.dumps({'folder': str(current / 'rest')}))
    history = b'{"failed":{"status":"failed","detail":"must remain"}}'
    (manual / 'cycle-history.json').write_bytes(history)
    orphan = manual / 'cycle-history.json.interrupted.tmp'
    orphan.write_bytes(b'uncommitted duplicate history')
    stale(tmp_path / '.tmp/scratch/output.bin')
    stale(tmp_path / '.tmp/manual-work/.keep')
    original = tmp_path / 'artifacts/images_to_convert/original.png'
    template = tmp_path / 'artifacts/samples/manual.svg'
    for path in (original, template):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'protected original')
    result = temporary.clean_temporary(tmp_path, force=True)
    assert not old.exists() and not (tmp_path / '.tmp/scratch').exists()
    assert (current / 'current.log').read_bytes() == b'latest log'
    assert (manual / 'cycle-history.json').read_bytes() == history
    assert not orphan.exists()
    assert (tmp_path / '.tmp/manual-work/.keep').exists()
    assert original.read_bytes() == template.read_bytes() == b'protected original'
    assert result['removed_bytes'] > 0


def test_cleanup_never_touches_an_active_test_run_or_leased_workspace(tmp_path):
    manual = tmp_path / '.tmp/manual-tests'
    run = manual / '20261230-100000-aaaaaaaa'
    run.mkdir(parents=True)
    (run / 'live.log').write_bytes(b'active')
    leased = tmp_path / '.tmp/leased'
    stale(leased / 'output.bin')
    test_lock = temporary.acquire_lock(manual / 'rest.lock')
    lease = temporary.acquire_lock(leased / '.active.lock')
    assert test_lock is not None and lease is not None
    try:
        result = temporary.clean_temporary(tmp_path, force=True, now=time.time() + 2 * temporary.STALE_SECONDS)
        assert result['active_tests']
        assert (run / 'live.log').read_bytes() == b'active'
        assert (leased / 'output.bin').exists()
    finally:
        lease.close()
        test_lock.close()
    temporary.clean_temporary(tmp_path, force=True, now=time.time() + 2 * temporary.STALE_SECONDS)
    assert not run.exists() and not leased.exists()


def test_capacity_recovers_from_disposable_tmp_without_raising_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 50)
    (tmp_path / 'original.png').write_bytes(b'o' * 60)
    stale(tmp_path / '.tmp/old-output/file', b'x' * 50)
    storage.ensure_capacity(tmp_path / 'output', 20)
    assert not (tmp_path / '.tmp/old-output').exists()
    assert (tmp_path / 'original.png').read_bytes() == b'o' * 60
    assert storage.PROJECT_BYTES == 100


def test_large_gui_manifest_is_lossless_and_budget_counts_compressed_bytes(tmp_path, monkeypatch):
    from tools.build_catalog_inventory import write_report, read_json
    from src.imageConverterCatalog import read_json as catalog_json
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 300_000)
    row = {'image': 'original.png', 'selected': None, 'description': 'authored text ' * 100_000}
    output = tmp_path / 'report'
    summary = {'schema': 'catalog_inventory_v1'}
    write_report(tmp_path, output, [row], summary, {}, standalone_html=False)
    assert (output / 'manifest.json.gz').is_file()
    assert not (output / 'manifest.json').exists()
    assert storage.tree_bytes(output) < 64_000
    first = read_json(output / 'manifest.json')
    assert first == catalog_json(output / 'manifest.json')
    assert first['rows'][0]['description'] == row['description']
    assert first['summary'] == summary
    row['description'] = 'small replacement'
    write_report(tmp_path, output, [row], summary, {}, standalone_html=False)
    assert (output / 'manifest.json').exists() and not (output / 'manifest.json.gz').exists()
    assert read_json(output / 'manifest.json')['rows'][0]['description'] == 'small replacement'


def test_packed_preserved_objects_restore_originals_and_manual_template_exactly(tmp_path):
    from tools.reduce_repository_storage import compact_gui, pack_preserved_objects, restore_gui_job
    job_id = 'a' * 32
    folder = tmp_path / 'artifacts/gui' / job_id
    folder.mkdir(parents=True)
    original, template = b'original pixels', b'<svg>manual template</svg>'
    (folder / 'source.png').write_bytes(original)
    (folder / 'sample.svg').write_bytes(template)
    (folder / 'job.json').write_text(json.dumps({'status': 'done', 'description': 'authored'}))
    compact_gui(tmp_path, apply=True)
    packed = pack_preserved_objects(tmp_path)
    assert packed['verified_objects'] == 2
    assert not (tmp_path / 'artifacts/preserved_gui/objects').exists()
    restore_gui_job(job_id, tmp_path)
    assert (folder / 'source.png').read_bytes() == original
    assert (folder / 'sample.svg').read_bytes() == template


def test_repack_refuses_to_remove_a_changed_original(tmp_path):
    from tools.reduce_repository_storage import pack_preserved_objects
    folder = tmp_path / 'artifacts/preserved_gui/objects'
    folder.mkdir(parents=True)
    digest = hashlib.sha256(b'original').hexdigest()
    path = folder / (digest + '.png')
    path.write_bytes(b'changed original')
    with pytest.raises(ValueError, match='hash mismatch'):
        pack_preserved_objects(tmp_path)
    assert path.read_bytes() == b'changed original'


def test_completed_attempts_remain_readable_importable_and_appendable_after_compression(tmp_path):
    from src.imageConverterPreview import AttemptJournal, compact_completed_journals
    from src.imageConverterHistoryIndex import HistoryIndex
    folder = tmp_path / 'artifacts/gui' / ('b' * 32)
    folder.mkdir(parents=True)
    (folder / 'job.json').write_text(json.dumps({'status': 'done'}))
    (folder / 'source.png').write_bytes(b'protected source')
    (folder / 'sample.svg').write_bytes(b'manual template')
    journal = AttemptJournal(folder)
    for number in range(100):
        assert journal.append('<svg>' + str(number) + 'x' * 1000 + '</svg>', number + 1)
    original = journal.records.read_bytes()
    last = journal.read(100)
    assert compact_completed_journals(tmp_path) > 64_000
    assert not journal.records.exists()
    assert journal.read(100) == last
    assert journal.page(after=98)['total'] == 100
    assert journal.best()['svg'].startswith('<svg>0')
    with HistoryIndex(tmp_path / 'index.sqlite') as history:
        assert history.import_journal('source', journal.records, folder.name) == 100
        assert history.import_journal('source', journal.records, folder.name) == 0
    assert journal.append('<svg>continued</svg>', 1)
    assert journal.records.read_bytes().startswith(original)
    assert journal.read(101)['svg'] == '<svg>continued</svg>'
    assert (folder / 'source.png').read_bytes() == b'protected source'
    assert (folder / 'sample.svg').read_bytes() == b'manual template'


def test_attempt_compression_skips_running_jobs(tmp_path):
    from src.imageConverterPreview import compact_completed_journals
    folder = tmp_path / 'artifacts/gui' / ('c' * 32)
    folder.mkdir(parents=True)
    (folder / 'job.json').write_text(json.dumps({'status': 'running'}))
    data = b'x' * 100_000
    (folder / 'attempts.jsonl').write_bytes(data)
    assert compact_completed_journals(tmp_path) == 0
    assert (folder / 'attempts.jsonl').read_bytes() == data


def test_finished_verification_copy_is_removed_only_after_its_own_runner_unlocks(tmp_path):
    snapshot = tmp_path / '.tmp/check-copy'
    manual = snapshot / '.tmp/manual-tests'
    manual.mkdir(parents=True)
    (snapshot / 'copied-source.py').write_bytes(b'disposable verification copy')
    (manual / 'latest-rest.json').write_text(json.dumps({
        'folder': str(manual / 'one/rest'), 'status': 'passed'}))
    lock = temporary.acquire_lock(manual / 'rest.lock')
    try:
        temporary.clean_temporary(tmp_path, force=True)
        assert snapshot.exists()
    finally:
        lock.close()
    temporary.clean_temporary(tmp_path, force=True)
    assert not snapshot.exists()


def test_bytecode_is_disposable_but_unexpected_cache_contents_are_protected(tmp_path):
    cache = tmp_path / 'src/__pycache__'
    cache.mkdir(parents=True)
    (cache / 'generated.pyc').write_bytes(b'cache')
    protected = tmp_path / 'tests/__pycache__'
    protected.mkdir(parents=True)
    (protected / 'manual.svg').write_bytes(b'manual content')
    (tmp_path / 'src/original.py').write_bytes(b'source')
    temporary.clean_temporary(tmp_path, force=True)
    # No scratch root means no maintenance yet; creation enables normal startup.
    (tmp_path / '.tmp').mkdir(exist_ok=True)
    temporary.clean_temporary(tmp_path, force=True)
    assert not cache.exists()
    assert (protected / 'manual.svg').read_bytes() == b'manual content'
    assert (tmp_path / 'src/original.py').read_bytes() == b'source'


@pytest.mark.skipif(os.name != 'nt', reason='Windows junction semantics')
def test_completed_copy_unlinks_shared_python_environment_without_removing_programs(tmp_path):
    import _winapi
    programs = tmp_path / '.venv'
    programs.mkdir()
    (programs / 'python.exe').write_bytes(b'protected installed program')
    snapshot = tmp_path / '.tmp/check-copy'
    manual = snapshot / '.tmp/manual-tests'
    manual.mkdir(parents=True)
    (manual / 'latest-rest.json').write_text(json.dumps({
        'folder': str(manual / 'one/rest'), 'status': 'passed'}))
    _winapi.CreateJunction(str(programs), str(snapshot / '.venv'))
    temporary.clean_temporary(tmp_path, force=True)
    assert not snapshot.exists()
    assert (programs / 'python.exe').read_bytes() == b'protected installed program'


def test_history_compaction_keeps_failures_exact_and_preserves_passed_ordering(tmp_path):
    manual = tmp_path / '.tmp/manual-tests'
    manual.mkdir(parents=True)
    failed = {'nodeid': 'failure', 'status': 'failed', 'detail': 'unresolved',
              'finished_at': 3, 'attempts': 2, 'problem': {'detail': 'all evidence retained'}}
    passed = {'nodeid': 'pass', 'status': 'passed', 'finished_at': 2, 'attempts': 4,
              'seconds': .5, 'log': 'obsolete/log', 'artifacts': 'removed/workspace'}
    path = manual / 'cycle-history.json'
    path.write_text(json.dumps({'failure': failed, 'pass': passed}))
    temporary.clean_temporary(tmp_path, force=True)
    saved = json.loads(path.read_text())
    assert saved['failure'] == failed
    assert saved['pass'] == {k: passed[k] for k in ('nodeid', 'status', 'finished_at', 'attempts', 'seconds')}
