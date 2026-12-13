"""Persistent visual acceptance stays bound to the reviewed bitmap/SVG pair."""
import copy
import csv
import io
import json
import sys
from types import SimpleNamespace

import pytest

from src.imageConverterCatalog import CatalogError, CatalogQuality
from src.imageConverterCatalogConversion import CatalogConversion, checked_attempt, failure_order
from test_catalog_inventory import SVG, quality
from test_catalog_quality_server import catalog, wait_for
from tools import build_catalog_inventory as inventory


@pytest.fixture
def failing(catalog):
    rows, summary, _ = inventory.build(catalog.root, measure=lambda *args: quality(False, .003))
    inventory.write_report(catalog.root, catalog.report_folder(), rows, summary, {})
    return catalog


def decide(catalog, accepted=True, **changes):
    row = catalog.payload()['rows'][0]
    values = dict(filename=row['filename'], image_sha256=row['image_sha256'],
                  svg_sha256=(row.get('selected') or {}).get('svg_sha256', '0'*64), accepted=accepted)
    values.update(changes)
    return catalog.set_manual_acceptance(**values)


def test_acceptance_is_green_distinct_reversible_and_persistent(failing):
    before = copy.deepcopy(failing.payload())
    manifest = (failing.report_folder()/'manifest.json').read_bytes()
    assert failure_order(before['rows'][0]) is not None
    assert decide(failing)['accepted']
    row = failing.payload()['rows'][0]
    assert row['status'] == 'manual_pass' and row['measured_status'] == 'pixel_fail'
    assert row['selected']['measurement'] == before['rows'][0]['selected']['measurement']
    assert row['archive'] == before['rows'][0]['archive']
    assert row['manual_acceptance']['accepted_at']
    assert failure_order(row) is None
    attempt = checked_attempt(dict(result=True, svg_sha256=row['selected']['svg_sha256']), row)
    assert attempt['catalog_passed'] is True and attempt['passed'] is False
    assert failing.payload()['labels']['manual_pass'] == 'Manuell bestanden'
    summary = failing.payload()['summary']
    assert summary['catalog_statuses'] == {'manual_pass': 1}
    assert summary['groups'][row['group']]['statuses'] == {'manual_pass': 1}
    assert (failing.report_folder()/'manifest.json').read_bytes() == manifest
    exported = next(csv.DictReader(io.StringIO(failing.export_csv().decode('utf-8-sig'))))
    assert exported['status'] == 'manual_pass' and exported['measured_status'] == 'pixel_fail'
    assert exported['accepted_svg_sha256'] == row['selected']['svg_sha256']
    assert exported['manually_accepted_at'] == row['manual_acceptance']['accepted_at']
    reloaded = CatalogQuality(failing.root, failing.directory, failing.stop_process)
    try:
        assert reloaded.payload()['rows'][0]['status'] == 'manual_pass'
        assert not decide(reloaded, False)['accepted']
        assert reloaded.payload()['rows'][0]['status'] == 'pixel_fail'
        assert 'manual_acceptance' not in reloaded.payload()['rows'][0]
    finally:
        reloaded.close()
    restored = CatalogQuality(failing.root, failing.directory, failing.stop_process)
    try:
        assert restored.payload()['rows'][0]['status'] == 'pixel_fail'
    finally:
        restored.close()


def test_running_background_queue_drops_accepted_and_restores_revoked_image(failing):
    service = CatalogConversion(failing, SimpleNamespace(), SimpleNamespace())
    assert len(service._ranked()) == 1
    # An active service and inspection do not prevent a visual decision.
    failing.conversion_owner = service
    assert decide(failing)['accepted']
    assert service._ranked() == []
    decide(failing, False)
    assert len(service._ranked()) == 1
    failing.conversion_owner = None


def test_deleting_another_image_does_not_bake_acceptance_into_the_measured_report(failing):
    raw = json.loads((failing.report_folder()/'manifest.json').read_text(encoding='utf-8'))
    second = copy.deepcopy(raw['rows'][0])
    source = failing.root/'artifacts/images_to_convert/AA0011.jpg'
    source.write_bytes((failing.root/second['image']).read_bytes())
    second.update(filename=source.name, image=source.relative_to(failing.root).as_posix(),
                  all_source_paths=[source.relative_to(failing.root).as_posix()],
                  archived=False, archive={})
    rows = [*raw['rows'], second]
    inventory.write_report(failing.root, failing.report_folder(), rows,
                           inventory.catalog_summary(failing.root, rows), {})
    decide(failing)
    failing.delete_images(['AA0011.jpg'])
    assert failing.payload()['rows'][0]['status'] == 'manual_pass'
    decide(failing, False)
    assert failing.payload()['rows'][0]['status'] == 'pixel_fail'
    manifest = json.loads((failing.report_folder()/'manifest.json').read_text(encoding='utf-8'))
    assert manifest['rows'][0]['status'] == 'pixel_fail'


def test_fresh_measurements_and_new_candidates_keep_the_reviewed_svg_selected(failing):
    decide(failing)
    accepted = copy.deepcopy(failing.payload()['rows'][0])
    candidate = failing.root/'artifacts/converted_images/catalog_background_svgs/new/AA0010.svg'
    candidate.parent.mkdir(parents=True)
    candidate.write_text(SVG+'\n', encoding='utf-8')
    raw = json.loads((failing.report_folder()/'manifest.json').read_text(encoding='utf-8'))
    rows, summary = inventory.update_candidate(failing.root, raw, 'AA0010.jpg', candidate,
                                               measure=lambda *args: quality(True))
    inventory.write_report(failing.root, failing.report_folder(), rows, summary, {})
    row = failing.payload()['rows'][0]
    assert row['status'] == 'manual_pass'
    assert row['selected']['svg_sha256'] == accepted['selected']['svg_sha256']
    assert row['manual_acceptance'] == accepted['manual_acceptance']
    decide(failing, False)
    assert failing.payload()['rows'][0]['status'] == 'pixel_pass'
    assert failing.payload()['rows'][0]['selected']['svg'] == candidate.relative_to(failing.root).as_posix()


def test_older_inflight_report_cannot_erase_acceptance(failing, monkeypatch, tmp_path):
    stale = (failing.report_folder()/'manifest.json').read_text(encoding='utf-8')
    worker = tmp_path/'publish.py'
    worker.write_text('''import pathlib, sys, time
folder=pathlib.Path(sys.argv[1]); (folder/'ready').touch()
while not (folder/'release').exists(): time.sleep(.02)
(folder/'report').mkdir(); (folder/'report/manifest.json').write_text(sys.argv[2], encoding='utf-8')
''', encoding='utf-8')
    monkeypatch.setattr(failing, 'command', lambda folder, *args: [sys.executable, str(worker), str(folder), stale])
    job = failing.start()
    folder = failing.directory/job['id']
    try:
        wait_for(folder/'ready')
        decide(failing)
    finally:
        (folder/'release').touch()
        failing.thread.join(10)
    assert failing.snapshot()['status'] == 'done'
    assert failing.payload()['rows'][0]['status'] == 'manual_pass'
    rows, summary, _ = inventory.build(failing.root, measure=lambda *args: quality(False))
    inventory.write_report(failing.root, failing.report_folder(), rows, summary, {})
    assert failing.payload()['rows'][0]['status'] == 'manual_pass'


@pytest.mark.parametrize('target', ['source', 'svg'])
@pytest.mark.parametrize('operation', ['change', 'remove'])
def test_changed_or_missing_files_invalidate_acceptance_without_server_restart(failing, target, operation):
    row = copy.deepcopy(failing.payload()['rows'][0])
    decide(failing)
    path = failing.root/(row['image'] if target == 'source' else row['selected']['svg'])
    if operation == 'change':
        path.write_bytes(path.read_bytes()+b'changed')
    else:
        path.unlink()
    assert failing.payload()['rows'][0]['status'] == 'pixel_fail'
    with pytest.raises(CatalogError, match='geändert oder fehlt'):
        decide(failing)


@pytest.mark.parametrize('changes', [dict(accepted='true'), dict(accepted=None), dict(filename=[]),
    dict(image_sha256='x'), dict(svg_sha256=[]), dict(svg_sha256='0'*64),
    dict(image_sha256='0'*64), dict(filename='../AA0010.jpg')])
def test_bad_or_stale_requests_do_not_create_an_acceptance(failing, changes):
    with pytest.raises(CatalogError):
        decide(failing, **changes)
    assert failing.manual_acceptances == {}
    assert failing.payload()['rows'][0]['status'] == 'pixel_fail'


def test_reservation_overrides_a_previous_visual_acceptance(failing):
    decide(failing)
    config = failing.root/'config'
    config.mkdir(exist_ok=True)
    (config/'real_composition_holdout_new.json').write_text(json.dumps(dict(
        evaluation_policy=dict(status='sealed_unrun'), cases=[dict(file='AA0010.jpg')])))
    assert failing.payload()['rows'][0]['status'] == 'reserved'
    with pytest.raises(CatalogError) as error:
        decide(failing)
    assert error.value.status == 403


def test_storage_failure_keeps_previous_decision(failing, monkeypatch):
    import src.imageConverterCatalog as module
    def fail(*args):
        raise OSError('Disk full')
    monkeypatch.setattr(module, 'atomic_json', fail)
    with pytest.raises(CatalogError, match='nicht gespeichert'):
        decide(failing)
    assert failing.manual_acceptances == {}
    assert failing.payload()['rows'][0]['status'] == 'pixel_fail'


@pytest.mark.parametrize('status', ['no_svg', 'source_conflict', 'auxiliary'])
def test_ineligible_rows_cannot_be_accepted(failing, status):
    row = failing.payload()['rows'][0]
    row['status'] = status
    if status == 'no_svg':
        row['selected'] = None
    if status == 'auxiliary':
        row['role'] = 'auxiliary'
    with pytest.raises(CatalogError):
        decide(failing)
    assert failing.manual_acceptances == {}


def test_accepted_pair_with_fresh_passing_measurements_uses_pixel_pass_label(failing):
    decide(failing)
    accepted=failing.payload()['rows'][0]['selected']['svg_sha256']
    raw=json.loads((failing.report_folder()/'manifest.json').read_text(encoding='utf-8'))
    row=raw['rows'][0]
    for candidate in row['candidates']:
        if candidate['svg_sha256']==accepted:
            candidate['measurement']=quality(True)
    row['selected']['measurement']=quality(True)
    row['status']='pixel_pass'
    inventory.write_report(failing.root,failing.report_folder(),raw['rows'],
                           inventory.catalog_summary(failing.root,raw['rows']),{})
    displayed=failing.payload()['rows'][0]
    assert displayed['status']=='pixel_pass'
    assert displayed['manual_acceptance']
    assert displayed['measured_status']=='pixel_pass'
    decide(failing,False)
    assert failing.payload()['rows'][0]['status']=='pixel_pass'
    assert 'manual_acceptance' not in failing.payload()['rows'][0]
