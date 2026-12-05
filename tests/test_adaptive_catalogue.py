"""The measurement must reject unfair pairs and preserve negative findings."""
import copy
import json

import pytest

from tools.evaluate_adaptive_catalogue import ARMS, MANIFEST, compare, validate_manifest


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
    assert len(manifest['cases']) == 33
    assert sum(c['split'] == 'regression' for c in manifest['cases']) == 11
    assert {c['historical_status'] for c in manifest['cases']} >= {'pixel_pass', 'pixel_fail', 'no_svg'}
    assert {c['shard'] for c in manifest['cases']} == {0, 1, 2}
    assert next(c['image'] for c in manifest['cases'] if c['name'] == 'BackColorPopUp').endswith('.JPG')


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
