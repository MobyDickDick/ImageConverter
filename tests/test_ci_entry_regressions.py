"""Standalone CI entry points must retain the frozen evidence contract."""
import hashlib
import json

import pytest

from tools import evaluation_metadata as metadata


def archived_input(tmp_path):
    relative = 'artifacts/evaluation/sample/descriptions.xml'
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    content = b'<root><description>frozen</description></root>'
    target.write_bytes(content)
    (target.parent / 'summary.json').write_text('{}', encoding='utf-8')
    metadata.pack(tmp_path)
    return relative, target, content


def test_standalone_manifest_restores_only_its_frozen_input(tmp_path, monkeypatch):
    from tools import evaluate_adaptive_catalogue as evaluation
    relative, target, content = archived_input(tmp_path)
    registry = tmp_path / 'owned.json'
    monkeypatch.setenv('ICC_EVIDENCE_REGISTRY', str(registry))
    monkeypatch.setattr(evaluation, 'ROOT', tmp_path)
    evaluation.validate_manifest(dict(cases=[], training_names=[], descriptions=relative,
        descriptions_sha256=hashlib.sha256(content).hexdigest()))
    assert target.read_bytes() == content
    assert not (target.parent / 'summary.json').exists()
    metadata.release(registry, root=tmp_path)
    assert not target.exists()


def test_frozen_input_preserves_local_corrections_and_manifest_rejects_them(tmp_path, monkeypatch):
    from tools import evaluate_adaptive_catalogue as evaluation
    relative, target, content = archived_input(tmp_path)
    target.write_bytes(b'<root>corrected</root>')
    registry = tmp_path / 'owned.json'
    monkeypatch.setenv('ICC_EVIDENCE_REGISTRY', str(registry))
    monkeypatch.setattr(evaluation, 'ROOT', tmp_path)
    with pytest.raises(ValueError, match='Frozen catalogue text changed'):
        evaluation.validate_manifest(dict(cases=[], training_names=[], descriptions=relative,
            descriptions_sha256=hashlib.sha256(content).hexdigest()))
    assert target.read_bytes() == b'<root>corrected</root>'
    assert not registry.exists()


def test_corrupt_archived_input_is_not_published(tmp_path):
    relative, target, _ = archived_input(tmp_path)
    index_path = tmp_path / 'tests/fixtures/evaluation-metadata/index.json'
    index = json.loads(index_path.read_text(encoding='utf-8'))
    index['sample']['files'][relative]['sha256'] = '0' * 64
    index_path.write_text(json.dumps(index), encoding='utf-8')
    with pytest.raises(ValueError, match='Evidence hash mismatch'):
        metadata.ensure_file(relative, root=tmp_path)
    assert not target.exists()


def test_retained_checkpoint_carries_description_approval_without_rendering(tmp_path):
    from types import SimpleNamespace
    import numpy as np
    from src.iCCModules.imageCompositeConverterDeadline import _checkpoint_row
    table = tmp_path / 'description.xml'
    table.write_text('<root><entry key="sample"><beschreibung>Ein Kreis mit unbekanntem Zusatz.</beschreibung></entry></root>', encoding='utf-8')
    app = SimpleNamespace(Action=SimpleNamespace(calculateDelta2Stats=lambda a, b: (0., 0.),
        calculateSpatialDelta2Quality=lambda a, b: {}), getBaseNameFromFile=lambda name: name)
    row = _checkpoint_row(app, dict(filename='sample.png', csv_path=str(table), iteration_budget=1),
        dict(rendered=np.zeros((10, 10, 3)), svg='<svg><circle cx="5" cy="5" r="3"/></svg>'),
        np.zeros((10, 10, 3)))
    assert row['search_satisfactory'] is True
    assert row['overall_approval'] is False and row['status'] == 'draft'
    assert row['description_contract']['original_text'] == 'Ein Kreis mit unbekanntem Zusatz.'


def test_ci_profile_never_refreshes_or_implicitly_rechecks_the_archive(monkeypatch):
    import sys
    from tools import run_pytest_profile as profile
    calls = []
    monkeypatch.delenv('RECHECK_SATISFACTORY_ARCHIVE', raising=False)
    monkeypatch.setattr(sys, 'argv', ['run_pytest_profile.py', 'extended', 'tests/test_ci_entry_regressions.py'])
    monkeypatch.setattr(profile.subprocess, 'call', lambda command, **kw: calls.append((command, kw)) or 0)
    assert profile.main() == 0
    assert len(calls) == 1 and calls[0][0][1:3] == ['-m', 'pytest']
    assert 'RECHECK_SATISFACTORY_ARCHIVE' not in calls[0][1]['env']


@pytest.mark.parametrize('offset,radius,accepted', [(12, 10, True), (20, 10, False), (25, 10, False), (0, 5, False)])
def test_partial_overlap_requires_intersecting_native_silhouettes(offset, radius, accepted):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    claims = description_assertions('Zwei Kreise. Die Formen überlappen sich teilweise.')
    assert not claims['description_scene']['uncompiled_relations']
    svg = (f'<svg><circle cx="20" cy="20" r="10"/>'
           f'<circle cx="{20+offset}" cy="20" r="{radius}"/></svg>')
    if accepted:
        validate_svg_assertions(svg, claims)
    else:
        with pytest.raises(ValueError, match='broken_relations'):
            validate_svg_assertions(svg, claims)


@pytest.mark.parametrize('damage', ['none', 'separated', 'transparent', 'masked', 'rgba', 'gradient_opacity'])
def test_existing_mixed_overlap_witness_obeys_compiled_inner_group(damage):
    from tools.evaluate_mixed_overlap import make_cases
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from xml.etree import ElementTree as ET
    case = make_cases(seed=983147, rounded=True)[0]
    claims = description_assertions(case['description'])
    assert not claims['description_scene']['uncompiled_relations']
    root = ET.fromstring(case['svg'])
    if damage == 'separated':
        root[-1].set('transform', 'translate(80 0)')
    elif damage == 'transparent':
        root[-1].set('fill-opacity', '.3')
    elif damage == 'masked':
        root.set('mask', 'url(#unknown)')
    elif damage == 'rgba':
        root[-1].set('fill', '#00000000')
    elif damage == 'gradient_opacity':
        next(node for node in root.iter() if node.tag.endswith('stop')).set('stop-opacity', '.2')
    if damage == 'none':
        validate_svg_assertions(ET.tostring(root, encoding='unicode'), claims)
    else:
        with pytest.raises(ValueError, match='broken_relations|unsupported_overlap'):
            validate_svg_assertions(ET.tostring(root, encoding='unicode'), claims)


def test_disconnected_overlap_groups_keep_the_explicit_group_count():
    from tools.evaluate_mixed_overlap import make_cases
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    case = make_cases(seed=983147, groups=2)[0]
    validate_svg_assertions(case['svg'], description_assertions(case['description']))
    with pytest.raises(ValueError, match='broken_relations'):
        validate_svg_assertions(case['svg'], description_assertions(case['description'].replace('2 getrennte', '3 getrennte')))


@pytest.mark.parametrize('wording', ['Die Formen überlappen teilweise.', 'Die Formen überdecken sich teilweise.',
                                   'Die Kreise überlappen sich teilweise.'])
def test_bounded_overlap_wording_keeps_the_same_native_condition(wording):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    claims = description_assertions('Zwei Kreise. '+wording)
    assert not claims['description_scene']['uncompiled_relations']
    validate_svg_assertions('<svg><circle cx="20" cy="20" r="10"/><circle cx="32" cy="20" r="10"/></svg>', claims)


def test_reported_overlap_cli_retains_output_and_passes_independent_geometry(tmp_path):
    from tools.evaluate_mixed_overlap import make_cases
    from tools.evaluate_layered_scene import check_objects
    from tools.run_plan_b_variations import write_cases, run_case, measure_quality
    from tools.evaluate_svg_text_baseline import render_librsvg
    import cv2
    case = make_cases(seed=983147, rounded=True)[0]
    write_cases([case], tmp_path)
    result = run_case(case, tmp_path, timeout=20, iterations=1000,
        keep_debug_artifacts=False, extra_cli_args=('--search-seconds', '5', '--search-max-seconds', '5'))
    assert result['satisfactory'], result
    assert result['blocked_svg_reads'] == []
    svg = (tmp_path/result['output_svg']).read_text(encoding='utf-8')
    assert check_objects(svg, case['expected_objects'])['passed']
    image = cv2.imread(str(tmp_path/case['case_id']/'input'/(case['case_id']+'.png')))
    assert measure_quality(image, svg, render_fn=render_librsvg, description=case['description'])['satisfactory']


def test_sealed_checkpoint_counts_open_description_as_draft_not_validated(tmp_path):
    from src.iCCModules.imageCompositeConverterBatchRunState import RunArchive, buildCompletionManifestImpl
    inputs, vectors = tmp_path/'inputs', tmp_path/'vectors'
    inputs.mkdir(); vectors.mkdir()
    rows = {}
    for name, approved in [('checked', True), ('open', False)]:
        source, svg = b'input bytes', b'<svg/>'
        (inputs/(name+'.png')).write_bytes(source)
        (vectors/(name+'.svg')).write_bytes(svg)
        rows[name+'.png'] = dict(search_satisfactory=True, overall_approval=approved,
            source_file_sha256=hashlib.sha256(source).hexdigest(), svg_sha256=hashlib.sha256(svg).hexdigest())
    completion = buildCompletionManifestImpl(run_id='test', started_at='', input_count=2,
        result_map=rows, failures=[], run_seed=0, resumed_result_count=0)
    archive = RunArchive(tmp_path/'reports', 'test', svg_dir=vectors, input_dir=inputs)
    checkpoint = archive.commit(dict(stage='complete'), rows, [], completion=completion)
    sealed = json.loads((archive.reports/checkpoint['completion_manifest_path']).read_text(encoding='utf-8'))
    for report in (completion, checkpoint, sealed):
        assert report['pixel_pass_count'] == 2
        assert report['validated_count'] == report['draft_count'] == 1


@pytest.mark.parametrize('extra', ['', '<circle cx="7" cy="7" r="2"/>'])
def test_uncompiled_claim_retains_only_a_draft_and_keeps_inventory_rejection(extra):
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    from src.imageConverterSample import render_svg
    svg = '<svg width="40" height="40"><circle cx="20" cy="20" r="10" fill="gray"/>'+extra+'</svg>'
    image = render_svg(svg, 40, 40)
    selection = ModelSelection(image, 'Ein Kreis. Die Farbe ist vertikal symmetrisch.',
        lambda content, w, h: render_svg(content, w, h))
    outcome = selection.run([('native', lambda: dict(svg=svg), True)])
    if extra:
        assert outcome.candidate is None and outcome.state == 'exhausted'
    else:
        assert outcome.state == 'draft' and outcome.candidate is not None
        assert outcome.candidate['selection_quality']['passed']
        assert outcome.candidate['description_gaps']
