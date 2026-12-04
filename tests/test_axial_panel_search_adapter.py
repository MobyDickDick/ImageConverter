"""Real-render acceptance for the second SEARCH-ROUTES-03 specialist."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules import imageCompositeConverterAxialPanel as panel
from src.iCCModules.imageCompositeConverterAxialPanelSearch import AxialPanelAdapter
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, pixel_quality
from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
from tools.evaluate_axial_panel import independent_cases
from tools.run_plan_b_variations import render


def error(a, b):
    return float(np.mean((a.astype(float)-b)**2))


def run(case, seed=17, budget=600, renderer=render, session=None):
    image = render(case['svg'], case['width'], case['height'])
    session = session or ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=seed, render_budget=budget)
    session.bind_reference(image)
    with image_search(session):
        result = panel.fit_axial_panel(case['width'], case['height'], description=case['description'],
            image=image, render_fn=renderer, error_fn=error)
    return result, session


@pytest.mark.parametrize('case', list(independent_cases()))
@pytest.mark.parametrize('seed', [17, 18, 2**64-1])
def test_independent_palettes_sizes_axes_keep_fast_path_and_shared_accounting(case, seed):
    result, session = run(case, seed)
    assert result is not None
    assert result['search_adapter']['name'] == 'axial_panel_shared_v1'
    assert result['evaluations'] == session.renderings <= 5
    assert session.search_seed == seed
    root = ET.fromstring(result['svg'])
    assert len(root.findall('{*}rect')) == 1
    assert not root.findall('.//{*}image') and not root.findall('.//{*}path')
    assert len(root.findall('.//{*}stop')) in (2, 4)
    assert pixel_quality(render(case['svg'], case['width'], case['height']), result['rendered'])['passed']


def poor_analytic_colors(monkeypatch):
    original = panel.np.linalg.lstsq
    def underestimated(*args, **kwargs):
        colors, *rest = original(*args, **kwargs)
        return colors*.55, *rest
    monkeypatch.setattr(panel.np.linalg, 'lstsq', underestimated)


def test_bad_start_measures_new_geometry_and_replays_full_seed(monkeypatch):
    poor_analytic_colors(monkeypatch)
    case = list(independent_cases())[2]
    image = render(case['svg'], case['width'], case['height'])
    def attempt(seed):
        calls, errors = [], []
        def renderer(svg, w, h):
            rect = ET.fromstring(svg).find('{*}rect')
            calls.append(tuple(rect.get(k) for k in ('x', 'y', 'width', 'height')))
            raster = render(svg, w, h)
            errors.append(error(image, raster))
            return raster
        result, session = run(case, seed, renderer=renderer)
        assert 5 < session.renderings <= 512
        assert len(set(calls)) > 8
        assert min(errors) < errors[0]
        assert result is None or pixel_quality(image, result['rendered'])['passed']
        return calls, session.render_sequence_sha256
    first = attempt(2**64-1)
    assert attempt(2**64-1) == first
    second = attempt(17)
    assert set(first[0]) != set(second[0]) and first[1] != second[1]


def test_budget_deadline_and_cache_include_analytic_and_shared_probes(monkeypatch):
    poor_analytic_colors(monkeypatch)
    case = list(independent_cases())[2]
    calls = []
    def renderer(svg, w, h):
        calls.append(svg)
        return render(svg, w, h)
    result, session = run(case, budget=8, renderer=renderer)
    assert result is None and len(calls) == session.renderings == 8
    assert session.reason() == 'render_limit'

    now = [0.]
    session = ImageSearch(SearchPolicy(seconds=.3, max_seconds=.3), clock=lambda: now[0], seed=17, render_budget=600)
    def slow(svg, w, h):
        now[0] += .11
        return render(svg, w, h)
    result, session = run(case, renderer=slow, session=session)
    assert result is None and session.renderings == 3 and session.reason() == 'time_limit'


def test_good_analytic_result_is_cached_across_reentry():
    case = next(independent_cases())
    result, session = run(case)
    before = session.renderings
    repeated, session = run(case, session=session)
    assert repeated['svg'] == result['svg']
    assert repeated['evaluations'] == 0 and session.renderings == before
    assert session.render_cache_hits > 0


@pytest.mark.parametrize('axis', [0, 1])
@pytest.mark.parametrize('seed', [17, 18, 2**64-1])
def test_small_interior_mark_is_not_hidden_by_a_clean_majority(axis, seed):
    case = list(independent_cases())[6]
    image = render(case['svg'], case['width'], case['height'])
    image[4:7, 5:15] = 0
    if axis == 0:
        image = image.transpose(1, 0, 2).copy()
        case = dict(case, width=case['height'], height=case['width'],
                    description=case['description'].replace('vertikalen', 'horizontalen'))
    session = ImageSearch(SearchPolicy(), seed=seed, render_budget=600)
    session.bind_reference(image)
    with image_search(session):
        result = panel.fit_axial_panel(case['width'], case['height'], description=case['description'],
            image=image, render_fn=render, error_fn=error)
    assert result is None
    assert session.renderings == 0


def test_supported_impossible_and_unsupported_contracts_are_distinct():
    case = next(independent_cases())
    image = np.full((case['height'], case['width'], 3), 255, np.uint8)
    session = ImageSearch(SearchPolicy(), seed=17, render_budget=32)
    session.bind_reference(image)
    with image_search(session):
        selection = ModelSelection(image, case['description'], render)
        result = selection.run([('panel', lambda: panel.fit_axial_panel(case['width'], case['height'],
            description=case['description'], image=image, render_fn=render, error_fn=error),
            panel.panel_contract(case['description']) is not None)])
        assert result.state == 'exhausted'
        selection = ModelSelection(image, 'Ein Kreis.', render)
        result = selection.run([('panel', lambda: pytest.fail('unsupported fit called'),
                                 panel.panel_contract('Ein Kreis.') is not None)])
        assert result.state == 'unsupported'
    assert session.renderings == 0


@pytest.mark.parametrize('case', [list(independent_cases())[2], list(independent_cases())[5]])
def test_production_dispatcher_uses_the_axial_contract_and_preserves_adapter_diagnostics(case, monkeypatch):
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    monkeypatch.setattr(runtime, '_try_load_sample_svg', lambda **kwargs: pytest.fail('reference read'))
    image = render(case['svg'], case['width'], case['height'])
    name = 'anonymous_panel'
    description, params = Reflection({name: case['description']}).parseDescription(name, name+'.png')
    logs, outputs = [], []
    result = runtime.runNonCompositeIterationImpl(mode='auto', params=params, stripe_strategy=None,
        semantic_mode_visual_override=False, width=case['width'], height=case['height'],
        base_name=name, description=description, perc_img=image, img_path=name+'.png',
        print_fn=lambda *a: None, render_embedded_raster_svg_fn=lambda *a: pytest.fail('embedded raster'),
        build_gradient_stripe_svg_fn=lambda *a, **k: None,
        build_gradient_stripe_validation_log_lines_fn=lambda **k: [], write_validation_log_fn=logs.append,
        render_svg_to_numpy_fn=render, record_render_failure_fn=lambda *a, **k: None,
        write_attempt_artifacts_fn=lambda svg, raster: outputs.append((svg, raster)), calculate_error_fn=error)
    assert result is not None
    assert logs[-1] == ['status=non_composite_raster_axial_panel', 'model_state=passed']
    assert params['axial_panel_registration']['search_adapter']['name'] == 'axial_panel_shared_v1'
    assert outputs and pixel_quality(image, outputs[-1][1])['passed']


@pytest.mark.parametrize('damage', ['nan', 'outside', 'crossed_knots', 'color', 'orientation'])
def test_domain_rejects_invalid_and_coupled_parameters(damage):
    contract = dict(axis=1, orientation='waagerechtes', paint='blaue', zones=False)
    adapter = AxialPanelAdapter(80, 30, contract, 4)
    p = adapter.pack([4, 3, 72, 18], [0, .3, .8, 1], [[120, 90, 60]]*4)
    assert adapter.valid(p)
    if damage == 'nan':
        p[0] = np.nan
    elif damage == 'outside':
        p[0] = -1
    elif damage == 'crossed_knots':
        p[4], p[5] = p[5], p[4]
    elif damage == 'color':
        p[-1] = 256/adapter.steps[-1]
    else:
        p[2] = 10/adapter.steps[2]
    assert not adapter.valid(p)
