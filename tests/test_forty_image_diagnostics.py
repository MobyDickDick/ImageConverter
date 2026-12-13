"""Prepared safety checks only; no conversion or renderer is launched."""
import hashlib
import json
import sys

import pytest

from tools import run_forty_image_diagnostics as runner
from tools import run_catalog_conversion as catalogue


def test_listing_never_starts_a_worker(tmp_path, monkeypatch, capsys):
    manifest = tmp_path/'manifest.json'
    manifest.write_text(json.dumps({'cases': [dict(id='one', class_id='panel_plain',
        cause_status='unknown')]}), encoding='utf-8')
    monkeypatch.setattr(runner, 'MANIFEST', manifest)
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(sys, 'argv', ['diagnostics'])

    def forbidden(*args, **kwargs):
        raise AssertionError('Listing must never launch a process')

    monkeypatch.setattr(runner.subprocess, 'Popen', forbidden)
    assert runner.main() == 0
    assert 'not started' in capsys.readouterr().out
    assert not (tmp_path/'.tmp').exists()


def test_newly_reserved_case_is_blocked_before_reading_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(catalogue, 'reserved_inputs', lambda root: ({'sealed.jpg'}, set()))
    with pytest.raises(ValueError, match='Reserved case'):
        runner.validate({}, dict(id='sealed', filename='SEALED.jpg', image_sha256='unused'))


def test_changed_frozen_original_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(catalogue, 'reserved_inputs', lambda root: (set(), set()))
    source = tmp_path/'original.jpg'
    source.write_bytes(b'changed source')
    case = dict(id='changed', filename='open.jpg', image_sha256=hashlib.sha256(b'original').hexdigest(),
        frozen_image='original.jpg', frozen_svg='selected.svg', selected=dict(svg_sha256='unused'),
        description_path='description.txt', description_sha256='unused')
    with pytest.raises(ValueError, match='Frozen input/runtime changed: original.jpg'):
        runner.validate(dict(description_tables=[], runtime_sha256={}), case)


def test_gui_success_message_cannot_override_independent_renderer_failure(tmp_path):
    folder = tmp_path/'01-example'
    folder.mkdir()
    (tmp_path/'summary.json').write_text(json.dumps(dict(remaining=0, records=[dict(
        case='01-example', status='completed', gui_message='Pixelprüfung bestanden.', export_pass=True)])),
        encoding='utf-8')
    (folder/'quality-comparison.json').write_text(json.dumps(dict(cases=[{}, dict(renderers=dict(
        mupdf=dict(satisfactory=True, failures=[]), librsvg=dict(satisfactory=False,
            failures=['foreground_iou_outside_limit'])))])), encoding='utf-8')
    result = runner.review_saved_run(tmp_path)
    assert result['measurements_completed'] == 1
    assert result['quality_passed'] == 0
    assert result['quality_failed'] == 1
    assert result['records'][0]['quality_status'] == 'failed'


def test_missing_second_renderer_is_unverified_even_if_first_passes():
    assert runner.quality_outcome(dict(cases=[{}, dict(renderers=dict(
        mupdf=dict(satisfactory=True)))])) == 'unverified'


def test_no_export_does_not_count_as_a_quality_pass():
    assert runner.quality_outcome(dict(cases=[dict(renderers=dict(
        mupdf=dict(satisfactory=True), librsvg=dict(satisfactory=True)))])) == 'no_export'
