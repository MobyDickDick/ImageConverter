"""Integrity, fail-closed evidence and externally annotated geometry controls."""
import copy
import json

import pytest

from tools.check_conversion_baseline_scene import check, straight_path
from tools.evaluate_conversion_baseline import (
    MANIFEST, actions_only, compare, earliest_failure, executable_cases,
    percentile, require_executable, validate_manifest,
)


def test_real_freeze_preserves_runtime_sources_whole_families_and_ap4():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    assert len([c for c in manifest['cases'] if c['split'] == 'development']) == 6
    assert len([c for c in manifest['cases'] if c['split'] == 'regression']) == 33
    assert len([f for f in manifest['families'] if f['split'] == 'reserved']) == 3
    assert all(c['split'] != 'reserved' for c in executable_cases(manifest))
    assert len(manifest['runtime_sha256']) >= 280


def test_reserve_is_rejected_before_any_compilation_or_conversion():
    case = dict(split='reserved', paths=[])
    with pytest.raises(ValueError, match='Reserved'):
        require_executable(case)
    from tools.evaluate_conversion_baseline import compile_diagnostic
    with pytest.raises(ValueError, match='Reserved'):
        compile_diagnostic('Ein Kreis.', case)


def test_local_conversion_entry_points_are_prohibited(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    with pytest.raises(RuntimeError, match='GitHub Actions'):
        actions_only()


def fixture():
    cases = [dict(name=f'f{i}', split='development', paths=['cli', 'gui'],
                  shard=i, sha256=f'pixels{i}') for i in range(3)]
    manifest = dict(cases=cases, repeats=3, shards=3, seed=42, annotation_limitations='bounded')
    reports = []
    for i, case in enumerate(cases):
        rows = [dict(name=case['name'], path=p, repeat=n, split='development',
            source_sha256=case['sha256'], description_sha256='text', seed=42,
            process_timeout=False, returncode=0, evidence_errors=[], complete_pass=False,
            runtime_raster_pass=True, total_seconds=1.+n, exported=True,
            first_complete_success_seconds_upper_bound=None,
            earliest_evidenced_failure='annotation_or_oracle_gap')
            for n in range(3) for p in case['paths']]
        reports.append(dict(shard=i, records=rows, revision='one', manifest_sha256='frozen', initialization_seconds=.1))
    return manifest, reports


@pytest.mark.parametrize('damage', ['missing', 'duplicate', 'reserved', 'description', 'pixels',
                                  'seed', 'timeout', 'execution', 'evidence', 'revision', 'shard'])
def test_incomplete_unfair_or_failed_measurement_never_appears_complete(damage):
    manifest, reports = fixture()
    row = reports[0]['records'][0]
    if damage == 'missing':
        reports[0]['records'].pop()
    elif damage == 'duplicate':
        reports[0]['records'].append(copy.deepcopy(row))
    elif damage == 'reserved':
        reports[0]['records'].append(dict(row, name='sealed'))
    elif damage == 'description':
        row['description_sha256'] = 'different'
    elif damage == 'pixels':
        row['source_sha256'] = 'different'
    elif damage == 'seed':
        row['seed'] = 9
    elif damage == 'timeout':
        row['process_timeout'] = True
    elif damage == 'execution':
        row['returncode'] = 1
    elif damage == 'evidence':
        row['evidence_errors'] = ['missing_search_context']
    elif damage == 'revision':
        reports[0]['revision'] = 'another'
    else:
        reports[0]['shard'] = 1
    with pytest.raises(ValueError):
        compare(reports, manifest)


def test_negative_quality_and_annotation_gaps_are_results_not_execution_success_claims():
    manifest, reports = fixture()
    result = compare(reports, manifest)
    assert result['measurement_complete'] and result['reserved_trials'] == 0
    assert result['totals']['development:gui']['complete_passes'] == [0, 0, 0]
    assert result['totals']['development:gui']['runtime_raster_passes'] == [3, 3, 3]
    assert result['quality_improvement_claim'] is None
    assert result['population_success_estimate'] is None
    assert result['totals']['development:cli']['median_seconds'] == 2.
    assert result['totals']['development:cli']['p95_seconds'] == 3.


def svg(content):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'+content+'</svg>'


HEAD = '<rect x="30" y="10" width="40" height="40" fill="url(#g)" stroke="gray"/>'
STEM = '<line x1="50" y1="50" x2="50" y2="85" stroke="gray"/>'
EXPECTED = dict(inventory=dict(square=1, line=1), relations=['stem_at_square_bottom_midpoint'])


def test_geometry_oracle_keeps_asymmetric_gradient_independent_of_geometry():
    gradient = '<defs><linearGradient id="g"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient></defs>'
    assert check(svg(gradient+HEAD+STEM), (100, 100), EXPECTED)['passed']


@pytest.mark.parametrize('fault', ['missing', 'circle', 'detached', 'extra', 'invisible'])
def test_external_annotation_rejects_wrong_inventory_and_connections(fault):
    content = HEAD+STEM
    if fault == 'missing':
        content = HEAD
    elif fault == 'circle':
        content = '<circle cx="50" cy="30" r="20"/>'+STEM
    elif fault == 'detached':
        content = HEAD+STEM.replace('y1="50"', 'y1="65"')
    elif fault == 'extra':
        content += '<circle cx="10" cy="10" r="2"/>'
    else:
        content = HEAD+STEM.replace('stroke="gray"', 'stroke="none" fill="none"')
    assert not check(svg(content), (100, 100), EXPECTED)['passed']


def test_unimplemented_encodings_are_unverified_not_proven_missing_geometry():
    result = check(svg('<path d="M 1 1 C 1 2 3 4 5 6"/>'), (100, 100), EXPECTED)
    assert result['status'] == 'unverified' and not result['passed'] and result['gaps']
    with pytest.raises(ValueError):
        straight_path('M 1 1 M 2 2 L 3 3')


def test_text_inventory_is_earliest_evidenced_violation_even_with_later_budget_exhaustion():
    assert earliest_failure(dict(inventory_matches_annotation=False), None,
        exported=False, timed_out=True, budget_stopped=True) == 'text_inventory'
    assert percentile([], .95) is None


def test_no_external_annotation_cannot_certify_complete_success():
    result = check(svg(HEAD+STEM), (100, 100), None)
    assert result['status'] == 'unverified' and not result['passed']
