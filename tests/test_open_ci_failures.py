"""Individual witnesses for the remaining saved CI failures."""
import json
import shutil
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest


def named_case(family, index):
    from tools.evaluate_primitive_scene import rotate_cases
    if family == 'visibility':
        from tools.evaluate_visibility_scene import make_cases
        return rotate_cases(make_cases(731829, 6, paraphrase=True))[index]
    from tools.evaluate_real_scene import make_cases
    return make_cases(762915, 6)[index]


@pytest.mark.parametrize('family', ['visibility', 'reference'])
@pytest.mark.parametrize('index', [2, 5])
def test_named_containment_preserves_depth_and_rejects_reversed_paint_order(family, index):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    case = named_case(family, index)
    assertions = description_assertions(case['description'])
    relation = next(r for r in assertions['description_scene']['relations'] if r['kind'] == 'partial_overlap_group')
    assert any(r[1] == 'innerhalb' for r in relation['visibility']['relations'])
    validate_svg_assertions(case['svg'], assertions)
    root = ET.fromstring(case['svg'])
    container = root
    while len(container) == 1 and container[0].tag.rsplit('}', 1)[-1] == 'g':
        container = container[0]
    # The enclosing shape must not cover its explicitly contained child.
    children = list(container)
    container.remove(children[1])
    container.append(children[1])
    with pytest.raises(ValueError):
        validate_svg_assertions(ET.tostring(root, encoding='unicode'), assertions)


def test_compiled_text_is_reused_without_sharing_mutable_contracts(monkeypatch):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    compile_text = language._compile_description_assertions
    calls = []
    def count(text):
        calls.append(text)
        return compile_text(text)
    language._cached_description_assertions.cache_clear()
    monkeypatch.setattr(language, '_compile_description_assertions', count)
    try:
        first = language.description_assertions('Zwei Kreise.')
        pristine = deepcopy(first)
        first['objects']['circle'] = 99
        first['description_scene']['objects'].clear()
        assert language.description_assertions('Zwei Kreise.') == pristine
        assert calls == ['Zwei Kreise.']
        assert language.description_assertions('Drei Kreise.')['objects']['circle'] == 3
        assert len(calls) == 2
    finally:
        language._cached_description_assertions.cache_clear()


def test_deferred_routes_load_once_and_keep_real_module_mutation(tmp_path, monkeypatch):
    import importlib
    import sys
    from concurrent.futures import ThreadPoolExecutor
    from src.iCCModules.imageCompositeConverterDependencies import deferred_module
    name = 'open_ci_deferred_route'
    marker = tmp_path/'loaded.txt'
    (tmp_path/(name+'.py')).write_text(
        'from pathlib import Path\n'+f'Path({str(marker)!r}).write_text("loaded")\n'+
        'value = 3\ndef work(): return value\n', encoding='utf-8')
    monkeypatch.syspath_prepend(str(tmp_path))
    route = deferred_module(name)
    assert name not in sys.modules and not marker.exists()
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert list(pool.map(lambda _: route.work(), range(4))) == [3]*4
        module = importlib.import_module(name)
        assert marker.read_text() == 'loaded'
        assert route.__dict__ is vars(module)
        monkeypatch.setattr(route, 'value', 7)
        assert module.work() == route.work() == 7
        route.temporary = True
        del route.temporary
        assert not hasattr(module, 'temporary')
    finally:
        monkeypatch.undo()
        sys.modules.pop(name, None)


def test_impossible_painter_orders_are_filtered_before_raster_ranking(monkeypatch):
    import numpy as np
    from src.iCCModules import imageCompositeConverterLayeredScene as layered
    objects = [dict(kind='rectangle', geometry=[x, 5., 12., 14., 0.],
                    fill=np.array([50., 80., 100.]), stroke=np.zeros(3)) for x in (5., 12., 28.)]
    image = np.full((48, 48, 3), 255, dtype=np.uint8)
    allocations = []
    full = np.full
    def record(shape, *args, **kwargs):
        if shape == image.shape:
            allocations.append(shape)
        return full(shape, *args, **kwargs)
    monkeypatch.setattr(layered.np, 'full', record)
    monkeypatch.setattr(layered, '_register', lambda *args, **kwargs: None)
    result = layered.fit_scene_groups(48, 48, image=image, groups=[[o] for o in objects],
        contract=dict(counts={'rectangle': 3}), render_fn=lambda *args: None, error_fn=lambda *args: 0.,
        compatible_fn=lambda scene, contract: all(a is b for a, b in zip(scene, objects)), all_orders=True)
    assert result is None
    assert len(allocations) == 1  # Five forbidden permutations need no raster.


def test_analytic_refinement_spends_its_first_proposals_on_geometry():
    import numpy as np
    from src.iCCModules.imageCompositeConverterFilledSymbols import _register
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration, configured_image_search
    proposals = []
    def build(p):
        proposals.append(p.copy())
        return '<svg values="'+repr(p.tolist())+'"/>'
    with search_configuration(seed=17, budget=32):
        with configured_image_search('geometry-first'):
            _register(np.zeros(4), 2, build, lambda p: True, np.zeros((8, 8, 3), dtype=np.uint8),
                lambda *args: np.zeros((8, 8, 3), dtype=np.uint8), lambda *args: 1.,
                'native_geometry_priority', geometry_first=True, max_evaluations=12, allow_portfolio=False)
    changed = [np.flatnonzero(p) for p in proposals[1:]]
    assert len(changed) == 11 and all(len(indices) == 1 and indices[0] < 2 for indices in changed)


def test_valid_native_scene_supplies_the_existing_exact_viewport_proof(monkeypatch):
    import numpy as np
    from src.iCCModules import imageCompositeConverterLayeredScene as layered
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    from tools.run_plan_b_variations import render
    image = np.full((48, 48, 3), 255, dtype=np.uint8)
    obj = dict(kind='rectangle', geometry=[5., 6., 12., 14., 0.],
               fill=np.array([50., 80., 100.]), stroke=np.zeros(3))
    checked = []
    def register(parameters, count, build, valid, *args, **kwargs):
        assert valid(parameters)
        svg = build(parameters)
        assert canvas.within_canvas(svg, 48, 48)
        plain = canvas.without_redundant_viewport_crop(svg)
        np.testing.assert_array_equal(render(svg, 48, 48), render(plain, 48, 48))
        checked.append(svg)
        return None
    monkeypatch.setattr(canvas, 'painted_bounds', lambda *a: pytest.fail('redundant bounds render'))
    monkeypatch.setattr(layered, '_register', register)
    layered.fit_scene_groups(48, 48, image=image, groups=[[obj]], contract=dict(counts={'rectangle': 1}),
        compatible_fn=lambda *args: True, render_fn=render, error_fn=lambda *args: 0.)
    assert len(checked) == 1


@pytest.mark.parametrize('damage', ['', 'lens', 'fractional', 'occluder'])
def test_cropped_visibility_check_matches_full_canvas_evidence(monkeypatch, damage):
    import itertools
    import numpy as np
    from src.iCCModules import imageCompositeConverterSceneVisibility as visibility
    from tools.run_plan_b_variations import render
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="70">'
           '<rect width="80" height="70" fill="white"/>'
           '<circle cx="30" cy="31" r="18" fill="#3169ac"/>'
           '<rect x="32" y="20" width="28" height="30" fill="#d88032"/>'
           '<circle cx="35" cy="27" r="5" fill="#3e9866"/></svg>')
    scene = [dict(kind='circle', geometry=[12., 13., 36., 36., 0.], fill=np.array([172., 105., 49.])),
             dict(kind='rectangle', geometry=[32., 20., 28., 30., 0.], fill=np.array([50., 128., 216.])),
             dict(kind='circle', geometry=[30., 22., 10., 10., 0.], fill=np.array([102., 152., 62.]))]
    pixels = render(svg, 80, 70)
    if damage == 'lens':
        pixels[32:42, 34:44] = 255
    elif damage == 'fractional':
        scene[0]['geometry'][0] += .375
    elif damage == 'occluder':
        scene[2]['geometry'][2:4] = [16., 16.]
    monkeypatch.setattr(visibility, 'compatible', lambda *args: True)
    # Preserve the original full-canvas algorithm as an independent reference
    # for this optimization, including the unchanged 8-pixel/85%/24 gates.
    yy, xx = np.indices(pixels.shape[:2], dtype=float)
    cores, envelopes = [], []
    for c in scene:
        x, y, w, h, sw = c['geometry']
        distance = (np.hypot(xx+.5-x-w/2, yy+.5-y-h/2)-w/2 if c['kind'] == 'circle' else
                    np.maximum(abs(xx+.5-x-w/2)-w/2, abs(yy+.5-y-h/2)-h/2))
        cores.append(distance < -sw/2-2)
        envelopes.append(distance < sw/2+2)
    accepted = True
    for i, j in itertools.combinations(range(len(scene)), 2):
        lens = cores[i] & cores[j]
        for later in range(j+1, len(scene)):
            lens &= ~envelopes[later]
        if lens.any() and (lens.sum() < 8 or np.mean(np.max(abs(
                pixels[lens].astype(float)-scene[j]['fill']), axis=1) <= 24) < .85):
            accepted = False
    assert visibility.observed_painter_order(pixels, scene, {}) is accepted


@pytest.mark.parametrize('approved', [False, True])
@pytest.mark.parametrize('damage', ['', 'svg', 'source', 'approval', 'validations'])
def test_native_pixel_evidence_never_promotes_a_draft(tmp_path, approved, damage):
    from tools.evaluate_fallback_structure import digest, persistent_model_evidence, validate_native_certificate
    svg, source = tmp_path/'result.svg', tmp_path/'source.png'
    svg.write_text('<svg/>', encoding='utf-8')
    source.write_bytes(b'original source')
    saved = dict(status='validated' if approved else 'draft', overall_approval=approved,
        search_satisfactory=True, svg_sha256=digest(svg), source_file_sha256=digest(source),
        search_control=dict(full_scene_validations=1))
    row = dict(case_id='native', **persistent_model_evidence(saved))
    assert row['model_confirmed'] is approved
    assert row['native_pixel_draft'] is not approved
    if damage == 'svg':
        svg.write_text('<svg changed="1"/>', encoding='utf-8')
    elif damage == 'source':
        source.write_bytes(b'changed source')
    elif damage == 'approval':
        row['native_certificate']['overall_approval'] = not approved
    elif damage == 'validations':
        row['native_certificate']['full_scene_validations'] = -1
    if damage:
        with pytest.raises(AssertionError, match='native model certificate'):
            validate_native_certificate(row, svg, source)
    else:
        validate_native_certificate(row, svg, source)


@pytest.mark.parametrize('case_name', ['fused_05', 'visibility_02', 'visibility_05', 'reference_02', 'reference_05'])
def test_reported_scene_exports_with_original_supervised_five_second_budget(tmp_path, case_name):
    import cv2
    from tools.evaluate_layered_scene import check_objects, local_checks
    from tools.run_plan_b_variations import run_case, write_cases, sha256
    if case_name == 'fused_05':
        fixture = Path(__file__).parent/'fixtures/open_ci_cases'
        case = json.loads((fixture/'fused_05.json').read_text(encoding='utf-8'))
        folder = tmp_path/'fused_05/input'
        folder.mkdir(parents=True)
        shutil.copyfile(fixture/'fused_05.png', folder/'fused_05.png')
        assert sha256((folder/'fused_05.png').read_bytes()) == case['input_sha256']
        table = ET.Element('root')
        entry = ET.SubElement(table, 'entry', key=case_name, kind='wurzelform')
        ET.SubElement(entry, 'beschreibung').text = case['description']
        ET.SubElement(ET.SubElement(entry, 'bilder'), 'bild').text = case_name+'.png'
        ET.ElementTree(table).write(folder/'descriptions.xml', encoding='utf-8')
    else:
        family, index = case_name.rsplit('_', 1)
        case = named_case(family, int(index))
        write_cases([case], tmp_path)
    result = run_case(case, tmp_path, timeout=30, iterations=64, extra_cli_args=(
        '--search-seed', '17', '--search-seconds', '5', '--search-max-seconds', '5'))
    assert result['satisfactory'], {k: result.get(k) for k in ('failures', 'converter_log_tail')}
    assert result['blocked_svg_reads'] == []
    svg = (tmp_path/result['output_svg']).read_text(encoding='utf-8')
    assert check_objects(svg, case['expected_objects'])['passed']
    image = cv2.imread(str(tmp_path/case['case_id']/'input'/(case['case_id']+'.png')))
    assert all(q['passed'] for q in local_checks(image, svg, case['expected_objects']))
