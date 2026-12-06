"""The full catalogue runner must never consume the sealed evaluation pool."""
import json
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from tools import run_catalog_conversion as runner


def test_all_new_reserve_members_are_excluded_by_name(tmp_path):
    manifest = json.loads((runner.PROJECT_ROOT/'artifacts/evaluation/conversion_baseline_v1/manifest.json').read_text())
    members = [m for f in manifest['families'] if f['split'] == 'reserved' for m in f['members']]
    assert len(members) == 24
    for item in members:
        (tmp_path/Path(item['path']).name).write_bytes(b'not decoded or converted')
    (tmp_path/'ordinary.jpg').write_bytes(b'ordinary')
    assert [p.name for p in runner.selected_images(tmp_path, 0, 1)] == ['ordinary.jpg']


def test_renaming_the_reserved_original_does_not_release_it(tmp_path):
    source = runner.PROJECT_ROOT/'artifacts/images_to_convert/GE0034.jpg'
    shutil.copyfile(source, tmp_path/'anonymous.jpg')
    assert runner.selected_images(tmp_path, 0, 1) == []


def test_historical_sealed_families_remain_excluded(tmp_path):
    for name in ('HC0010.JPG', 'Rail.jpg'):
        (tmp_path/name).write_bytes(b'not decoded')
    assert runner.selected_images(tmp_path, 0, 1) == []


def test_skipping_reserves_keeps_other_shard_assignments_stable(tmp_path):
    for name in ('a.jpg', 'AC0511_M.jpg', 'b.jpg', 'c.jpg', 'd.jpg'):
        (tmp_path/name).write_bytes(name.encode())
    ordered = sorted(tmp_path.iterdir())
    for shard in range(3):
        expected = [p for i, p in enumerate(ordered) if i % 3 == shard and p.name != 'AC0511_M.jpg']
        assert runner.selected_images(tmp_path, shard, 3) == expected


def test_invalid_reservation_fails_before_any_conversion(tmp_path, monkeypatch):
    root = tmp_path/'root'
    folder = root/'artifacts/evaluation/conversion_baseline_v1'
    folder.mkdir(parents=True)
    (folder/'manifest.json').write_text('{"schema":"wrong"}')
    inputs = tmp_path/'input'
    inputs.mkdir()
    (inputs/'ordinary.jpg').write_bytes(b'ordinary')
    monkeypatch.setattr(runner, 'PROJECT_ROOT', root)
    with pytest.raises(ValueError, match='reservation'):
        runner.selected_images(inputs, 0, 1)


def test_catalogue_entrypoint_launches_only_unreserved_sources(tmp_path, monkeypatch):
    inputs = tmp_path/'input'
    inputs.mkdir()
    (inputs/'GE0034.jpg').write_bytes(b'reserved')
    (inputs/'ordinary.jpg').write_bytes(b'ordinary')
    stale = tmp_path/'output/shard-00-of-01/inputs/ordinary'
    stale.mkdir(parents=True)
    (stale/'GE0034.jpg').write_bytes(b'old reserved input from another run')
    monkeypatch.setattr(sys, 'argv', ['catalogue', '--input-dir', str(inputs),
                                    '--output-dir', str(tmp_path/'output')])
    calls = []
    def convert(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(subprocess, 'run', convert)
    assert runner.main() == 0
    assert [c[c.index('--start')+1] for c in calls] == ['ordinary']
    exposed = Path(calls[0][3])
    assert [p.name for p in exposed.iterdir()] == ['ordinary.jpg']


def test_active_new_reserve_includes_calendar_and_marks_known_regression_exposure():
    data = json.loads((runner.PROJECT_ROOT/'config/real_composition_holdout_conversion_baseline.json').read_text())
    assert data['evaluation_policy']['status'] == 'sealed_unrun'
    assert {c['family'] for c in data['cases']} == {'standalone_triangles', 'clock_dial', 'calendar_grid'}
    assert all(not c['literal_filename_source_hits'] for c in data['cases'])
    assert data['initial_candidate_withdrawn']['family'] == 'three_bars'
    for case in data['cases']:
        assert set(case['source_sha256_by_file']) == set(case['family_members'])
        for filename, expected in case['source_sha256_by_file'].items():
            assert hashlib.sha256((runner.PROJECT_ROOT/'artifacts/images_to_convert'/filename).read_bytes()).hexdigest() == expected


def test_calendar_names_and_renamed_variants_stay_out_of_catalogue(tmp_path):
    (tmp_path/'GE0042_M.jpg').write_bytes(b'do not convert')
    shutil.copyfile(runner.PROJECT_ROOT/'artifacts/images_to_convert/GE0043_S.jpg', tmp_path/'renamed.jpg')
    assert runner.selected_images(tmp_path, 0, 1) == []
