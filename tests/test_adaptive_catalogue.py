"""The measurement must reject unfair pairs and preserve negative findings."""
import copy
import json
import subprocess

import pytest

from tools import evaluate_adaptive_catalogue as catalogue
from tools.evaluate_adaptive_catalogue import ARMS, MANIFEST, compare, validate_manifest


def test_librsvg_timeout_is_retried(monkeypatch):
    from tools.evaluate_svg_text_baseline import render_librsvg

    calls = []

    class Completed:
        stdout = b'png'

    def run(command, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise subprocess.TimeoutExpired(command, kwargs['timeout'])
        return Completed()

    monkeypatch.setattr('tools.evaluate_svg_text_baseline.find_librsvg',
                        lambda: 'rsvg-convert')
    monkeypatch.setattr('tools.evaluate_svg_text_baseline.cv2.imdecode',
                        lambda *args: __import__('numpy').zeros((20, 20, 3), dtype='uint8'))
    monkeypatch.setattr(subprocess, 'run', run)

    render_librsvg('<svg/>', 20, 20)
    assert len(calls) == 2
    assert all(call['timeout'] == 60 for call in calls)


def fixture():
    manifest = dict(cases=[dict(name='a', split='holdout')], repeats=3,
                    scope='test', baseline_commit='before')
    rows = [dict(name='a', family='f', split='holdout', repeat=n, arm=arm,
        passed=True, failures=[], total_seconds=2., search_seconds=1., renderings=20,
        failed_model_attempts=1, image_sha256='pixels', description_sha256='text')
        for n in range(3) for arm in ARMS]
    # Include a regression so the report cannot accidentally omit this split.
    manifest['cases'].append(dict(name='b', split='regression'))
    rows += [dict(r, name='b', split='regression') for r in list(rows)]
    report = dict(cases=rows, shard=0, revision='after', manifest_sha256='frozen',
                  training_sha256='trained', training=[])
    return manifest, report


def test_frozen_real_inputs_and_entire_visual_families_stay_separate():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    assert manifest['descriptions'] == 'artifacts/evaluation/adaptive_catalogue_v1/descriptions.xml'
    assert len(manifest['cases']) == 33
    assert sum(c['split'] == 'regression' for c in manifest['cases']) == 11
    assert {c['historical_status'] for c in manifest['cases']} >= {'pixel_pass', 'pixel_fail', 'no_svg'}
    assert {c['shard'] for c in manifest['cases']} == {0, 1, 2}
    assert next(c['image'] for c in manifest['cases'] if c['name'] == 'BackColorPopUp').endswith('.JPG')


def description_fixture(tmp_path, monkeypatch):
    monkeypatch.setattr(catalogue, 'ROOT', tmp_path)
    live = tmp_path/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'
    live.parent.mkdir(parents=True)
    original = b'\xef\xbb\xbf<catalogue>\r\n<text>Original</text>\r\n</catalogue>\r\n'
    live.write_bytes(original)
    path, digest = catalogue.freeze_description_table(tmp_path/'study')
    manifest = dict(cases=[], training_names=[], descriptions=path, descriptions_sha256=digest)
    return live, tmp_path/path, original, manifest


def test_live_catalogue_edits_do_not_change_frozen_study_input(tmp_path, monkeypatch):
    live, snapshot, original, manifest = description_fixture(tmp_path, monkeypatch)
    assert snapshot.read_bytes() == original
    live.write_bytes(b'<catalogue>Edited user description</catalogue>')
    validate_manifest(manifest)
    assert snapshot.read_bytes() == original


@pytest.mark.parametrize('damage', ['content', 'line_endings', 'missing'])
def test_frozen_description_corruption_is_still_rejected(tmp_path, monkeypatch, damage):
    _, snapshot, original, manifest = description_fixture(tmp_path, monkeypatch)
    if damage == 'missing':
        snapshot.unlink()
        with pytest.raises(FileNotFoundError):
            validate_manifest(manifest)
    else:
        snapshot.write_bytes(original.replace(b'Original', b'Changed') if damage == 'content'
                             else original.replace(b'\r\n', b'\n'))
        with pytest.raises(ValueError, match='Frozen catalogue text changed'):
            validate_manifest(manifest)


def test_an_existing_study_snapshot_cannot_be_overwritten(tmp_path, monkeypatch):
    live, snapshot, original, _ = description_fixture(tmp_path, monkeypatch)
    live.write_bytes(b'New live table')
    with pytest.raises(FileExistsError):
        catalogue.freeze_description_table(snapshot.parent)
    assert snapshot.read_bytes() == original


def test_placeholder_description_remains_a_failed_input_without_aborting_other_cases():
    text = 'Unzugeordnete Wurzelform bis zur fachlichen Zuordnung.'
    mapping = {'CASE1000': text, 'CASE1001': 'Ein grauer Kreis.'}
    description, error = catalogue.case_description(mapping, 'CASE1000_L.png')
    assert description == text
    assert error and 'Platzhalterbeschreibung' in error
    valid, error = catalogue.case_description(mapping, 'CASE1001_M.png')
    assert valid == 'ein grauer kreis.'
    assert error is None


def test_unresolved_variant_reference_preserves_its_exact_frozen_description():
    text = 'Form wie CASE9999_L.svg.'
    description, error = catalogue.case_description({'CASE1000': text}, 'CASE1000_S.png')
    assert description == text
    assert error


@pytest.mark.parametrize('damage', ['missing', 'duplicate', 'description', 'pixels'])
def test_incomplete_or_mismatched_pairs_are_rejected(damage):
    manifest, report = fixture()
    if damage == 'missing':
        report['cases'].pop()
    elif damage == 'duplicate':
        report['cases'].append(copy.deepcopy(report['cases'][0]))
    else:
        report['cases'][0]['description_sha256' if damage == 'description' else 'image_sha256'] = 'changed'
    with pytest.raises(ValueError):
        compare([report], manifest)


def test_equal_success_and_faster_time_is_not_the_stricter_ap4_success_target():
    manifest, report = fixture()
    for row in report['cases']:
        if row['arm'] == 'learned':
            row['total_seconds'] = 1.
    result = compare([report], manifest)
    assert not result['ap4_quality_target_met']
    assert result['totals']['holdout']['learned']['passed'] == [1, 1, 1]
    assert result['population_success_estimate'] is None


def test_success_regression_is_visible_even_when_aggregate_improves():
    manifest, report = fixture()
    row = next(r for r in report['cases'] if r['arm'] == 'learned')
    row.update(passed=False, failures=['description_contract'])
    result = compare([report], manifest)
    assert len(result['regressions']) == 2
    assert result['totals']['holdout']['learned']['failure_counts'] == {'description_contract': 1}
    assert not result['ap4_quality_target_met']


def test_more_passes_require_no_longer_total_time_and_no_lost_case():
    manifest, report = fixture()
    for row in report['cases']:
        if row['arm'] == 'baseline' and row['split'] == 'holdout':
            row.update(passed=False, failures=['no_exported_vector'])
    assert compare([report], manifest)['ap4_quality_target_met']
    for row in report['cases']:
        if row['arm'] == 'learned':
            row['total_seconds'] = 3.
    assert not compare([report], manifest)['ap4_quality_target_met']


def test_historical_pixel_pass_must_also_preserve_current_line_constraints():
    from tools.run_plan_b_variations import render, measure_quality
    source = ('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="60">'
              '<rect x="3" y="3" width="40" height="50" fill="#777777"/>'
              '<line x1="55" y1="30" x2="72" y2="30" stroke="#555555" stroke-width="1.5"/></svg>')
    image = render(source, 80, 60)
    missing_line = source[:source.index('<line')]+ '</svg>'
    assert measure_quality(image, missing_line)['satisfactory']
    assert catalogue.current_native_constraints(image, source, render)['passed']
    old = catalogue.current_native_constraints(image, missing_line, render)
    assert not old['passed'] and not old['line_structure_passed']
