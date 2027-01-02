"""Real size bounds and lossless protection of uploads/templates (KONS-08)."""
import gzip
import hashlib
import json
from pathlib import Path

import pytest

from src.iCCModules import imageCompositeConverterStorage as storage
from src.imageConverterPreview import AttemptJournal
from tools.reduce_repository_storage import compact_gui


def test_gui_compaction_keeps_originals_templates_results_and_complete_metadata(tmp_path):
    original, template = b'original image bytes', b'<svg>manually drawn</svg>'
    metadata = {'status': 'interrupted', 'description': 'Meine Beschreibung', 'sample_explicit': True}
    for number in range(2):
        folder = tmp_path / 'artifacts/gui' / f'{number:032x}'
        folder.mkdir(parents=True)
        (folder / 'job.json').write_text(json.dumps(metadata), encoding='utf-8')
        (folder / 'source.png').write_bytes(original)
        (folder / 'sample.svg').write_bytes(template)
        (folder / 'result.svg').write_bytes(b'<svg>result</svg>')
        (folder / 'attempts.jsonl').write_bytes(b'generated' * 100)
    preview = compact_gui(tmp_path)
    assert preview['jobs'] == 2 and preview['removed_jobs'] == 0
    result = compact_gui(tmp_path, apply=True)
    assert result['removed_jobs'] == 2
    with gzip.open(tmp_path / 'artifacts/preserved_gui/jobs.jsonl.gz', 'rt', encoding='utf-8') as stream:
        records = [json.loads(line) for line in stream]
    for record in records:
        assert record['job'] == metadata
        assert (tmp_path / record['files']['source.png']).read_bytes() == original
        assert (tmp_path / record['files']['sample.svg']).read_bytes() == template
    assert records[0]['files'] == records[1]['files']
    assert not list((tmp_path / 'artifacts/gui').iterdir())


def test_gui_compaction_refuses_missing_metadata_before_any_removal(tmp_path):
    folder = tmp_path / 'artifacts/gui' / ('a' * 32)
    folder.mkdir(parents=True)
    (folder / 'source.png').write_bytes(b'irreplaceable')
    with pytest.raises(ValueError, match='metadata missing'):
        compact_gui(tmp_path, apply=True)
    assert (folder / 'source.png').read_bytes() == b'irreplaceable'


def test_archived_job_can_be_restored_with_unchanged_template_without_restarting(tmp_path, monkeypatch):
    from tools.reduce_repository_storage import restore_gui_job
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    job_id = 'd' * 32
    folder = tmp_path / 'artifacts/gui' / job_id
    folder.mkdir(parents=True)
    (folder / 'source.png').write_bytes(b'original')
    (folder / 'sample.svg').write_bytes(b'manual template')
    (folder / 'job.json').write_text(json.dumps({'id': job_id, 'status': 'running', 'seed_retry': {'active': True}}), encoding='utf-8')
    compact_gui(tmp_path, apply=True)
    restore_gui_job(job_id, tmp_path)
    assert (folder / 'source.png').read_bytes() == b'original'
    assert (folder / 'sample.svg').read_bytes() == b'manual template'
    restored = json.loads((folder / 'job.json').read_bytes())
    assert restored['status'] == 'interrupted' and not restored['seed_retry']['active']


def test_journal_budget_keeps_complete_unicode_records_without_rotated_copies(tmp_path):
    path = tmp_path / 'progress.jsonl'
    line = json.dumps({'event': 'Grösse'}, ensure_ascii=False) + '\n'
    limit = len(line.encode('utf-8')) * 3
    for _ in range(30):
        storage.append_bounded(path, line, limit=limit)
    assert path.stat().st_size == limit
    assert len([json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]) == 3
    assert list(tmp_path.iterdir()) == [path]


def test_full_diagnostic_journal_still_publishes_final_accounting(tmp_path):
    path = tmp_path / 'progress.jsonl'
    for number in range(30):
        storage.append_bounded(path, json.dumps({'candidate': number}) + '\n', limit=100)
    final = json.dumps({'event': 'image_search_finished', 'renderings': 30}) + '\n'
    assert storage.append_bounded(path, final, limit=100, priority=True)
    assert path.stat().st_size <= 100
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    assert rows[-1]['renderings'] == 30 and rows[-1]['event'] == 'image_search_finished'


def test_search_journal_reserves_space_for_registration_and_model_outcomes(tmp_path):
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration, progress
    with search_configuration(directory=tmp_path):
        for number in range(500):
            progress('source', event='candidate_observed', payload='x' * 2000, number=number)
        progress('source', event='registration_finished', stop_reason='finalization_reserve')
        progress('source', event='model_outcome', model='semantic_raster_labeled_disk', state='draft')
        progress('source', event='image_search_context_finished', renderings=512)
    path = tmp_path / 'progress.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    assert path.stat().st_size <= storage.JOURNAL_BYTES
    assert any(row.get('stop_reason') == 'finalization_reserve' for row in rows)
    assert any(row.get('state') == 'draft' for row in rows)
    assert rows[-1]['renderings'] == 512


def test_persisted_reports_bound_generated_timelines_and_keep_authored_inputs(tmp_path):
    from src.imageConverterCatalog import atomic_json
    value = {'description': 'Originalbeschreibung', 'sample': '<svg>manuelle Vorlage</svg>',
             'continuation': {'improvement_history': list(range(100)), 'strategy_transitions': list(range(50)),
                              'final_quality': {'passed': False}, 'search_seed': 42}}
    output = tmp_path / 'report.json'
    atomic_json(output, value)
    saved = json.loads(output.read_bytes())
    assert saved['description'] == value['description'] and saved['sample'] == value['sample']
    assert saved['continuation']['improvement_history'] == list(range(4)) + list(range(96, 100))
    assert saved['continuation']['omitted_observations'] == {'improvement_history': 92, 'strategy_transitions': 42}
    assert saved['continuation']['final_quality'] == {'passed': False}
    assert len(value['continuation']['improvement_history']) == 100  # live search untouched


def test_upload_reserves_actual_normalized_png_before_creating_a_job(tmp_path, monkeypatch):
    import io
    import threading
    import numpy as np
    from PIL import Image
    from src.imageConverterGui import Jobs
    image = Image.fromarray(np.random.default_rng(7).integers(0, 256, (128, 128, 3), dtype=np.uint8))
    upload = io.BytesIO()
    image.save(upload, format='JPEG', quality=5)
    data = upload.getvalue()
    normalized = io.BytesIO()
    with Image.open(io.BytesIO(data)) as source:
        source.convert('RGB').save(normalized, format='PNG')
    assert len(normalized.getvalue()) > len(data)
    limit = 255_999  # Metadata reservation still applies; the uploaded input is exempt.
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', limit)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', limit)
    jobs = Jobs.__new__(Jobs)
    jobs.directory = tmp_path / 'jobs'
    jobs.directory.mkdir()
    jobs.lock, jobs.jobs = threading.RLock(), {}
    jobs.catalog_description = lambda name: ''
    with pytest.raises(storage.StorageLimitError):
        jobs.upload('original.jpg', data)
    assert not list(jobs.directory.iterdir())


def test_worker_handoff_checks_serialized_size_before_writing_partial_files(tmp_path, monkeypatch):
    from src.iCCModules.imageCompositeConverterDeadline import _atomic_pickle
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 128)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 128)
    directory = tmp_path / 'output'
    directory.mkdir()
    @storage.conversion_storage
    def publish(output_root=None):
        _atomic_pickle(Path(output_root) / 'completed.pickle', {'render_memo': b'x' * 1024})
    with pytest.raises(storage.StorageLimitError):
        publish(output_root=directory)
    assert not list(directory.iterdir())


@pytest.mark.parametrize('persistent', [False, True])
def test_attempt_budget_preserves_committed_offsets_and_readable_records(tmp_path, monkeypatch, persistent):
    monkeypatch.setattr(storage, 'ATTEMPT_BYTES', 700)
    journal = AttemptJournal(tmp_path, persistent=persistent)
    retained = 0
    for index in range(50):
        record = journal.append('<svg>' + 'x' * 50 + '</svg>', index)
        retained += record is not None
    journal.close()
    assert 0 < retained < 50
    assert storage.tree_bytes(tmp_path) <= 700
    assert journal.count == retained
    assert journal.read(retained)['svg'].startswith('<svg>')


def test_full_budget_rejects_new_work_without_deleting_user_files(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    original = tmp_path / 'result.bin'
    original.write_bytes(b'x' * 90)
    output = tmp_path / 'output'
    with pytest.raises(storage.StorageLimitError, match='Resultatbudget'):
        storage.ensure_capacity(output, 11)
    assert original.read_bytes() == b'x' * 90 and not output.exists()


def test_current_output_growth_is_counted_between_project_snapshots(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    (tmp_path / 'result.bin').write_bytes(b'x' * 50)
    output = tmp_path / 'output'
    output.mkdir()
    storage.ensure_capacity(output, 25)
    (output / 'generated.svg').write_bytes(b'y' * 30)
    with pytest.raises(storage.StorageLimitError, match='Resultatbudget'):
        storage.ensure_capacity(output, 21)
    assert (tmp_path / 'result.bin').read_bytes() == b'x' * 50


def test_installed_dependencies_and_git_are_the_only_project_exclusions(tmp_path):
    for name in ('.git', '.venv', 'vendor', 'src', 'artifacts', '.tmp'):
        folder = tmp_path / name
        folder.mkdir()
        (folder / 'file').write_bytes(b'x' * 10)
    assert storage.tree_bytes(tmp_path, project=True) == 30


def test_nested_installed_programs_do_not_block_conversion_but_tmp_data_counts(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    checkout = tmp_path / '.tmp' / 'check'
    for name in ('.git', '.venv', 'venv', 'vendor'):
        folder = checkout / name
        folder.mkdir(parents=True)
        (folder / 'installed-program').write_bytes(b'x' * 200)
    (checkout / 'report.json').write_bytes(b'x' * 20)
    (tmp_path / 'result.bin').write_bytes(b'x' * 50)
    assert storage.tree_bytes(tmp_path, project=True) == 70
    output = tmp_path / 'output'
    storage.ensure_capacity(output, 25)
    storage.ensure_capacity(output, 31)  # Temporary files use their own budget.
    with pytest.raises(storage.StorageLimitError, match='Resultatbudget'):
        storage.ensure_capacity(output, 51)
    assert (tmp_path / 'result.bin').read_bytes() == b'x' * 50


def test_history_database_stops_at_its_size_limit_and_remains_readable(tmp_path):
    from src.imageConverterHistoryIndex import HistoryIndex
    with HistoryIndex(tmp_path / 'history.sqlite') as history:
        for number in range(600):
            history.add('source', 'job', number, {'svg': '<svg>' + str(number) + 'x' * 10000 + '</svg>'})
        assert history.saturated
        assert 0 < len(list(history.observations('source'))) < 600
    assert (tmp_path / 'history.sqlite').stat().st_size <= 2_000_000


def test_archive_retains_only_latest_revision_and_its_reachable_evidence(tmp_path):
    from src.iCCModules.imageCompositeConverterBatchRunState import RunArchive
    archive = RunArchive(tmp_path / 'reports', 'catalog-test', svg_dir=tmp_path / 'vectors', input_dir=tmp_path / 'inputs')
    for number in range(12):
        committed = archive.commit({'stage': 'complete'}, {'a.png': {'generation': number}}, [])
    revisions = list((archive.root / 'revisions').iterdir())
    assert len(revisions) == 1
    result = json.loads((archive.reports / committed['result_map_path']).read_bytes())
    row = json.loads((archive.reports / result['a.png']['row_path']).read_bytes())
    assert row['generation'] == 11
    assert len(list((archive.root / 'objects').iterdir())) <= 3


def test_completed_run_retention_keeps_previous_and_partial_runs(tmp_path):
    from src.iCCModules.imageCompositeConverterBatchRunState import RunArchive
    reports = tmp_path / 'reports'
    archives = []
    for number in range(4):
        archive = RunArchive(reports, f'catalog-20261230T00000{number}Z-1234abcd', svg_dir=tmp_path / 'vectors', input_dir=tmp_path / 'inputs')
        archive.commit({'stage': 'initial_pass' if number == 0 else 'complete'}, {}, [])
        archives.append(archive)
    assert archives[0].root.exists()  # interrupted work is never guessed disposable
    assert not archives[1].root.exists()
    assert archives[2].root.exists() and archives[3].root.exists()


def test_interrupted_cleanup_refuses_a_changed_manual_template(tmp_path, monkeypatch):
    from tools.reduce_repository_storage import restore_gui_job, finish_gui_removal
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    job_id = 'e' * 32
    folder = tmp_path / 'artifacts/gui' / job_id
    folder.mkdir(parents=True)
    (folder / 'job.json').write_text(json.dumps({'id': job_id, 'status': 'ready'}), encoding='utf-8')
    (folder / 'sample.svg').write_bytes(b'original manual template')
    compact_gui(tmp_path, apply=True)
    restore_gui_job(job_id, tmp_path)
    (folder / 'sample.svg').write_bytes(b'new manual correction')
    with pytest.raises(ValueError, match='Protected file changed'):
        finish_gui_removal(tmp_path)
    assert (folder / 'sample.svg').read_bytes() == b'new manual correction'


@pytest.mark.parametrize('outcome', ['success', 'failure', 'cancel'])
def test_batch_storage_context_is_released_on_every_exit(tmp_path, monkeypatch, outcome):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    @storage.conversion_storage
    def convert(output_root=None):
        assert storage._runtime.directory == output_root
        if outcome == 'failure':
            raise ValueError('conversion failed')
        if outcome == 'cancel':
            raise KeyboardInterrupt()
    try:
        convert(output_root=tmp_path / 'output')
    except (ValueError, KeyboardInterrupt):
        pass
    assert storage._runtime.directory is None


def test_successful_test_worker_releases_only_generated_fixtures(tmp_path):
    from tools.manual_test_runner import discard_successful_test_data
    artifacts = tmp_path / 'artifacts'
    artifacts.mkdir()
    (artifacts / 'huge.png').write_bytes(b'generated')
    (tmp_path / 'pytest.log').write_text('passed', encoding='utf-8')
    (tmp_path / 'junit.xml').write_text('<testsuite/>', encoding='utf-8')
    discard_successful_test_data(tmp_path)
    assert not artifacts.exists()
    assert (tmp_path / 'pytest.log').read_text(encoding='utf-8') == 'passed'
    assert (tmp_path / 'junit.xml').exists()


def test_catalog_retention_keeps_current_and_unknown_user_folders(tmp_path):
    for name in ('a' * 32, 'b' * 32):
        report = tmp_path / name / 'report'
        report.mkdir(parents=True)
        (report / 'summary.json').write_text('{"schema":"catalog_inventory_v1"}', encoding='utf-8')
        (report / 'index.html').write_text('generated', encoding='utf-8')
    user = tmp_path / ('c' * 32)
    user.mkdir()
    (user / 'sample.svg').write_text('manual', encoding='utf-8')
    storage.retain_catalog_report(tmp_path, 'b' * 32)
    assert not (tmp_path / ('a' * 32)).exists()
    assert (tmp_path / ('b' * 32) / 'report/index.html').exists()
    assert (user / 'sample.svg').read_text(encoding='utf-8') == 'manual'


def test_ordinary_iteration_emits_vector_without_raster_diagnostics(tmp_path, monkeypatch):
    import numpy as np
    from src.iCCModules.imageCompositeConverterIterationRuntime import buildIterationArtifactCallbacksImpl
    monkeypatch.delenv('ICC_DIAGNOSTICS', raising=False)
    class Backend:
        def imwrite(self, *args):
            pytest.fail('Normal conversion must not write diagnostic rasters')
    callbacks = buildIterationArtifactCallbacksImpl(
        filename='sample.png', base_name='sample', log_path=None,
        svg_out_dir=str(tmp_path), diff_out_dir=str(tmp_path),
        target_img=np.full((4, 4, 3), 255, dtype=np.uint8), width=4, height=4,
        run_seed=1, pass_seed_offset=0, time_ns_fn=lambda: 0,
        render_svg_to_numpy_fn=lambda *args: np.full((4, 4, 3), 255, dtype=np.uint8),
        create_diff_image_fn=lambda *args: None, cv2_module=Backend())
    callbacks['write_attempt_artifacts']('<svg xmlns="http://www.w3.org/2000/svg" width="4" height="4"><rect width="4" height="4" fill="white"/></svg>')
    assert (tmp_path / 'sample.svg').exists()
    assert not list(tmp_path.glob('*.png'))


def test_worker_description_table_keeps_transitive_references_without_catalog_copies(tmp_path):
    from src.imageConverterGui import write_description_table
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingFromCsvImpl
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_similarity_description
    description = 'Wie Vorlage_A, aber mit weissem Hintergrund.'
    catalog = {'Vorlage_A': 'Wie Vorlage_B, aber grün.', 'Vorlage_B': 'Ein blauer Kreis.'}
    catalog.update({f'Unbenutzt_{n}': 'Keine benötigte Referenz.' * 10 for n in range(200)})
    table = tmp_path / 'description.csv'
    write_description_table(table, description, catalog)
    parsed = loadDescriptionMappingFromCsvImpl(str(table))
    assert resolve_similarity_description(description, parsed).text == resolve_similarity_description(description, catalog).text
    assert set(parsed) == {'UPLOAD', 'VORLAGE_A', 'VORLAGE_B'} or set(parsed) == {'UPLOAD', 'Vorlage_A', 'Vorlage_B'}
    assert table.stat().st_size < 1000


def test_historical_reports_are_restored_byte_for_byte_and_released_without_touching_inputs(tmp_path):
    from tools.evaluation_metadata import pack, restore, release, prepare_for_test
    study = tmp_path / 'artifacts/evaluation/example_study'
    study.mkdir(parents=True)
    original = b'{\n  "validated": false, "value": 1.25\n}\n'
    profile = b'<Wurzelformen><Beschreibung>Originaltext</Beschreibung></Wurzelformen>'
    (study / 'summary.json').write_bytes(original)
    (study / 'standard_profile.xml').write_bytes(profile)
    (study / 'original.png').write_bytes(b'original pixels')
    (study / 'manifest.json').write_bytes(b'{"source":"original.png"}')
    pack(tmp_path)
    assert not (study / 'summary.json').exists()
    assert (study / 'original.png').read_bytes() == b'original pixels'
    registry = tmp_path / '.tmp/registry.json'
    test = tmp_path / 'test_example.py'
    test.write_text("STUDY = 'example_study'\n", encoding='utf-8')
    prepare_for_test(test, registry, root=tmp_path)
    assert (study / 'summary.json').read_bytes() == original
    assert (study / 'standard_profile.xml').read_bytes() == profile
    release(registry, root=tmp_path)
    assert not (study / 'summary.json').exists()
    assert (study / 'manifest.json').read_bytes() == b'{"source":"original.png"}'


@pytest.mark.parametrize('failed', [False, True])
def test_parent_owned_workspace_is_released_for_success_and_failed_worker(tmp_path, failed):
    from contextlib import nullcontext
    from tools.test_workspace import worker_workspace
    attempt = tmp_path / 'attempt'
    with pytest.raises(RuntimeError) if failed else nullcontext():
        with worker_workspace(attempt, {'failed': failed}) as artifacts:
            assert not artifacts.is_relative_to(tmp_path)
            artifacts.mkdir()
            (artifacts / 'generated.png').write_bytes(b'generated test data')
            (artifacts / 'worker.log').write_text('actual diagnostic', encoding='utf-8')
            if failed:
                raise RuntimeError('worker failure')
    assert not artifacts.parent.exists()
    assert not json.loads((attempt / 'test-data-retention.json').read_text())['artifacts_retained']
    if failed:
        assert 'actual diagnostic' in (attempt / 'conversion-diagnostics.txt').read_text()


def test_retained_worker_diagnostics_have_a_total_budget(tmp_path, monkeypatch):
    from tools import test_workspace
    monkeypatch.setattr(test_workspace, 'DIAGNOSTIC_BYTES', 200)
    attempt = tmp_path / 'rest/tests/example/1'
    with test_workspace.worker_workspace(attempt, {'failed': True}) as artifacts:
        artifacts.mkdir()
        (artifacts / 'worker.log').write_bytes(b'x' * 1000 + b'final error')
    saved = attempt / 'conversion-diagnostics.txt'
    assert saved.stat().st_size <= 200
    assert saved.read_bytes().endswith(b'final error')


def test_failed_rest_selection_never_claims_passed_or_excluded_cases(tmp_path):
    from tools.manual_test_runner import failed_selection
    plan = {'new': [], 'exclude_files': [], 'exclude_nodes': ['tests/test_a.py::excluded']}
    previous = {'results': [dict(nodeid=f'tests/test_a.py::{name}', status=status)
                            for name, status in [('good', 'passed'), ('bad', 'failed'), ('excluded', 'failed')]]}
    assert failed_selection(previous, ['tests/test_a.py'], plan) == {'tests/test_a.py': ['tests/test_a.py::bad']}


def test_results_exclude_authored_material_and_use_separate_temporary_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    monkeypatch.setattr(storage, 'TEMPORARY_BYTES', 100)
    for relative in ('src/code.py', 'docs/description.md', 'artifacts/images_to_convert/a.png',
                     'artifacts/descriptions/a.csv', 'artifacts/samples/a.svg',
                     'artifacts/gui/job/source.png', 'artifacts/gui/job/sample.svg'):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'x' * 1000)
    temporary = tmp_path / '.tmp/work'
    temporary.mkdir(parents=True)
    (temporary / 'data.bin').write_bytes(b'x' * 90)
    output = tmp_path / 'artifacts/gui/job'
    storage.ensure_capacity(output, 90)
    (output / 'result.svg').write_bytes(b'x' * 90)
    remaining = 100 - storage.tree_bytes(tmp_path / '.tmp', project=True)
    storage.ensure_capacity(temporary, remaining)
    with pytest.raises(storage.StorageLimitError, match='Temporärbudget'):
        storage.ensure_capacity(temporary, remaining + 1)
    with pytest.raises(storage.StorageLimitError, match='budget'):
        storage.ensure_capacity(output, 11)
    (temporary / 'data.bin').write_bytes(b'x' * 101)
    storage._runtime.capacity_cache = None
    with pytest.raises(storage.StorageLimitError, match='Temporärbudget'):
        storage.ensure_capacity(output)


def test_result_budget_is_shared_across_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    previous = tmp_path / 'artifacts/gui/old'
    previous.mkdir(parents=True)
    (previous / 'result.svg').write_bytes(b'x' * 90)
    with pytest.raises(storage.StorageLimitError, match='Resultatbudget'):
        storage.ensure_capacity(tmp_path / 'artifacts/gui/new', 11)
    assert (previous / 'result.svg').read_bytes() == b'x' * 90


def test_input_reservation_checks_free_disk_but_exempts_result_quota(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 100)
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 100)
    storage.ensure_capacity(tmp_path / 'output', 1000, input_bytes=1000)
    monkeypatch.setattr(storage.shutil, 'disk_usage', lambda path: type('Usage', (), {'free': storage.FREE_BYTES + 999})())
    with pytest.raises(storage.StorageLimitError, match='freier Speicher'):
        storage.ensure_capacity(tmp_path / 'output', 1000, input_bytes=1000)


def test_transparent_compression_preserves_result_bytes(tmp_path):
    if storage.os.name != 'nt':
        pytest.skip('NTFS compression requires Windows')
    directory = tmp_path / 'artifacts/converted_images'
    directory.mkdir(parents=True)
    path = directory / 'result.svg'
    original = b'<svg>' + b' repeated vector coordinates ' * 10000 + b'</svg>'
    path.write_bytes(original)
    storage.compress_results(tmp_path)
    assert path.read_bytes() == original
    size = storage.stored_size(path, path.stat())
    if size == len(original):
        pytest.skip('Transparent compression unavailable on this volume')
    assert 0 < size < len(original)


def test_working_storage_defaults_allow_ten_gb_results_and_one_gb_temporary():
    assert storage.PROJECT_BYTES == 10_000_000_000
    assert storage.OUTPUT_BYTES == 10_000_000_000
    assert storage.TEMPORARY_BYTES == 1_000_000_000


def test_external_budget_error_reports_effective_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, 'ROOT', tmp_path / 'project')
    monkeypatch.setattr(storage, 'OUTPUT_BYTES', 2_000_000)
    monkeypatch.setattr(storage, 'FREE_BYTES', 0)
    with pytest.raises(storage.StorageLimitError, match=r'Ausgabebudget \(2 MB\)'):
        storage.ensure_capacity(tmp_path, additional=2_000_001)
