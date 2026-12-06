"""Integrity, fail-closed evidence and externally annotated geometry controls."""
import copy
import hashlib
import json

import pytest

from tools.check_conversion_baseline_scene import check, straight_path
from tools.evaluate_conversion_baseline import (
    MANIFEST, actions_only, compare, earliest_failure, executable_cases,
    percentile, require_executable, validate_manifest,
)


def test_real_freeze_preserves_runtime_sources_whole_families_and_ap4():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    validate_manifest(manifest, check_runtime=False)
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
    cases = [dict(name=f'f{i}', family=f'family{i}', split='development', paths=['cli', 'gui'],
                  shard=i, sha256=f'pixels{i}') for i in range(3)]
    manifest = dict(cases=cases, repeats=3, shards=3, seed=42, annotation_limitations='bounded')
    reports = []
    for i, case in enumerate(cases):
        rows = [dict(name=case['name'], family=case['family'], path=p, repeat=n, split='development',
            source_sha256=case['sha256'], description='text',
            description_sha256=hashlib.sha256(b'text').hexdigest(), seed=42,
            process_timeout=False, returncode=0, evidence_errors=[], complete_pass=False,
            runtime_raster_pass=True, total_seconds=1.+n, preparation_seconds=.1,
            conversion_seconds=.7, certification_seconds=.2, exported=True,
            certification=dict(metrics=dict(mupdf=dict(satisfactory=True), librsvg=dict(satisfactory=True)),
                               native=dict(passed=False)),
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


VALVE = ('<rect x="10" y="30" width="20" height="20" stroke="gray"/>'
    '<polygon points="60,40 50,10 70,10"/><polygon points="60,40 50,70 70,70"/>'
    '<line x1="30" y1="40" x2="60" y2="40" stroke="gray"/>'
    '<line x1="10" y1="30" x2="30" y2="50" stroke="gray"/>'
    '<line x1="10" y1="50" x2="30" y2="30" stroke="gray"/>')
VALVE_EXPECTED = dict(inventory=dict(square=1, triangle=2, line=3), relations=[
    'two_triangles_share_vertex', 'head_stem_to_shared_vertex', 'square_diagonals'])
CIRCLE = ('<circle cx="50" cy="50" r="40"/>'
    '<line x1="30" y1="15" x2="30" y2="85" stroke="gray"/>'
    '<line x1="70" y1="15" x2="70" y2="85" stroke="gray"/>'
    '<line x1="35" y1="70" x2="65" y2="70" stroke="gray"/>'
    '<line x1="50" y1="70" x2="50" y2="40" stroke="gray"/>')
CIRCLE_EXPECTED = dict(inventory=dict(circle=1, line=4), relations=['two_chords_on_circle', 'inner_tee'])


@pytest.mark.parametrize('content,expected', [(VALVE, VALVE_EXPECTED), (CIRCLE, CIRCLE_EXPECTED)])
def test_other_frozen_relation_contracts_have_independent_positive_controls(content, expected):
    assert check(svg(content), (100, 100), expected)['passed']


@pytest.mark.parametrize('original,replacement', [('60,40 50,70', '60,47 50,70'),
    ('x2="60" y2="40"', 'x2="53" y2="40"'), ('x2="30" y2="50"', 'x2="30" y2="44"')])
def test_each_valve_relation_detects_damage(original, replacement):
    assert not check(svg(VALVE.replace(original, replacement)), (100, 100), VALVE_EXPECTED)['passed']


@pytest.mark.parametrize('original,replacement', [('x1="30" y1="15"', 'x1="30" y1="30"'),
                                               ('x1="50" y1="70"', 'x1="50" y1="60"')])
def test_circle_rim_and_tee_damage_are_independently_rejected(original, replacement):
    assert not check(svg(CIRCLE.replace(original, replacement)), (100, 100), CIRCLE_EXPECTED)['passed']


@pytest.mark.parametrize('fault', ['nan', 'negative', 'paint_renderer_missing', 'false_complete',
                                 'missing_certificate', 'false_first_success', 'fingerprint'])
def test_contradictory_certification_or_timing_is_rejected(fault):
    manifest, reports = fixture()
    row = reports[0]['records'][0]
    if fault == 'nan':
        row['total_seconds'] = float('nan')
    elif fault == 'negative':
        row['certification_seconds'] = -1
    elif fault == 'paint_renderer_missing':
        del row['certification']['metrics']['librsvg']
    elif fault == 'false_complete':
        row['complete_pass'] = True
    elif fault == 'missing_certificate':
        row['certification'] = None
    elif fault == 'false_first_success':
        row['first_complete_success_seconds_upper_bound'] = .1
    else:
        row['description'] = 'Unbound text'
    with pytest.raises(ValueError):
        compare(reports, manifest)


def test_manifest_and_measurement_revision_are_bound_to_the_aggregating_checkout():
    manifest, reports = fixture()
    with pytest.raises(ValueError, match='frozen manifest'):
        compare(reports, manifest, manifest_digest='another')
    with pytest.raises(ValueError, match='measured checkout'):
        compare(reports, manifest, revision='another')


def test_rejected_description_is_preserved_for_real_entry_point_measurement():
    from tools.evaluate_conversion_baseline import resolve_case, compile_diagnostic
    case = dict(path='artifacts/images_to_convert/ZZ0001.jpg', split='development',
                paths=['cli', 'gui'], expected=None)
    text = 'SVG-Bauteil: a.svg und freier Zusatztext'
    resolved = resolve_case(case, {'ZZ0001': text})
    assert text in resolved
    assert compile_diagnostic(resolved, case)['error']


def test_historical_inputs_remain_verifiable_but_measurement_rejects_runtime_drift():
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    manifest['runtime_sha256']['src/unmeasured_extra_module.py'] = 'changed'
    validate_manifest(manifest, check_runtime=False)
    with pytest.raises(ValueError, match='Runtime differs'):
        validate_manifest(manifest)


@pytest.mark.parametrize('field', ['split', 'family'])
def test_measurements_cannot_relabel_frozen_families_or_splits(field):
    manifest, reports = fixture()
    reports[0]['records'][0][field] = 'different'
    with pytest.raises(ValueError, match='split/family'):
        compare(reports, manifest)


@pytest.mark.parametrize('encoding', ['line', 'path'])
@pytest.mark.parametrize('attribute', ['visibility="hidden"', 'stroke-opacity="0"',
                                      'style="clip-path:url(#hidden)"', 'stroke-width="0"'])
def test_hidden_or_unverified_paint_cannot_prove_the_visible_stem(attribute, encoding):
    stem = STEM if encoding == 'line' else '<path d="M 50 50 L 50 85" stroke="gray"/>'
    result = check(svg(HEAD+stem.replace('/>', ' '+attribute+'/>')), (100, 100), EXPECTED)
    assert not result['passed'] and result['status'] == 'unverified'


@pytest.mark.parametrize('fault', ['valid', 'cli', 'missing_stop', 'not_running',
    'zero_exit', 'wrong_command', 'gui_error', 'not_deadline', 'no_renders', 'no_draft'])
def test_native_gui_deadline_requires_observed_cancellation_and_retains_journal_gap(fault):
    from tools.evaluate_conversion_baseline import witnessed_gui_model_deadline
    path = 'gui'
    stop = dict(was_running=True, returncode=1, command=['python', '-m', 'src.imageCompositeConverter'])
    gui = dict(status='done', search_stop_reason='time_limit', baseline_native_process_stops=[stop])
    events, drafts = [dict(event='candidate_rendered')], [dict(evaluations=12)]
    if fault == 'cli': path = 'cli'
    elif fault == 'missing_stop': gui['baseline_native_process_stops'] = []
    elif fault == 'not_running': stop['was_running'] = False
    elif fault == 'zero_exit': stop['returncode'] = 0
    elif fault == 'wrong_command': stop['command'] = ['python', '-m', 'src.imageConverterDraft']
    elif fault == 'gui_error': gui['status'] = 'error'
    elif fault == 'not_deadline': gui['search_stop_reason'] = 'cancelled'
    elif fault == 'no_renders': events = []
    elif fault == 'no_draft': drafts = []
    assert witnessed_gui_model_deadline(path, gui, events, drafts) is (fault == 'valid')


@pytest.mark.parametrize('raises', [False, True])
def test_stop_observer_preserves_native_call_return_and_exception(raises):
    from tools.evaluate_conversion_baseline import observe_native_stop
    from types import SimpleNamespace
    process = SimpleNamespace(pid=123, args=['native'], returncode=None)
    process.poll = lambda: process.returncode
    calls, observations = [], []
    def native_stop(actual):
        calls.append(actual)
        process.returncode = -9
        if raises:
            raise RuntimeError('native failure')
        return 'native result'
    observed = observe_native_stop(native_stop, observations, 0.)
    if raises:
        with pytest.raises(RuntimeError, match='native failure'):
            observed(process)
    else:
        assert observed(process) == 'native result'
    assert calls == [process]
    assert observations[0]['was_running'] is True
    assert observations[0]['returncode'] == -9
    assert observations[0]['pid'] == 123 and observations[0]['command'] == ['native']
