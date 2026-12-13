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
