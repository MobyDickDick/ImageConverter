"""Real model acceptance and bad-start exploration for the 17 native adapters."""
from functools import lru_cache
import importlib
from pathlib import Path
import runpy

import numpy as np
import pytest


def test_pump_repairs_pixel_satisfactory_but_semantically_invalid_history():
    import hashlib
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterPump import fit_pump_geometry
    _, image, fit = scenario('Pump')
    height, width = image.shape[:2]
    description = fit.__defaults__[0]
    legacy = fit_pump_geometry(geometry.buildGeometryIrFromDescriptionImpl(description),
        image=image, description=description, strict_direction=False,
        render_fn=lambda ir: render(geometry.renderGeometryIrToSvgImpl(width, height, ir), width, height),
        error_fn=lambda raster: float(np.square(image.astype(float)-raster).mean()))
    old_svg = geometry.renderGeometryIrToSvgImpl(width, height, legacy['geometry_ir'])
    assert hashlib.sha256(old_svg.encode()).hexdigest() == '8016c8273ae72e0bd926c510fe7c1b6c6ad523b8114c8a04ee4f7b60730c1b0d'
    assert pixel_quality(image, legacy['rendered'])['passed']
    with pytest.raises(ValueError, match='missing_related_objects'):
        validate_svg_assertions(old_svg, description_assertions(description))
    result = fit(image)
    assert result is not None
    svg = geometry.renderGeometryIrToSvgImpl(width, height, result['geometry_ir'])
    validate_svg_assertions(svg, description_assertions(description))
    assert pixel_quality(image, result['rendered'])['passed']
    assert result['final_error'] <= legacy['final_error']


from src.iCCModules import imageCompositeConverterGeometryIr as geometry
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, pixel_quality
from tools.run_plan_b_variations import render

ROOT = Path(__file__).resolve().parents[1]
MODELS = ('NestedPanel', 'RadialDisk', 'CheckboxCheckmark', 'ChevronPanel', 'GradientArrow',
          'SineDiagram', 'StepDiagram', 'GradientTube', 'SprayPanel', 'ZigzagPanel',
          'Pump', 'Checkmark', 'InteriorMark', 'LabeledSquare', 'SquareStem', 'TriangleStem', 'ThreeWayValve')


# This fixture deliberately contains an undeclared mark. Its intermediate fit
# must retain the raster evidence without certifying the complete scene.
EXPECTED_INVENTORY_REJECTIONS = {'InteriorMark': 'unexpected_described_objects'}


@lru_cache(None)
def reference(name):
    return runpy.run_path(str(ROOT/'tests'/('test_'+name+'.py')))


def scenario(name):
    module = importlib.import_module('src.iCCModules.imageCompositeConverter'+name)
    fixtures = {
        'RadialDisk': ('radial_disk_runtime', 'fit_radial_disk', lambda t: render(t['source_svg'](), 60, 50)),
        'GradientArrow': ('gradient_arrow_runtime', 'fit_gradient_arrow', lambda t: render(t['source_svg'](), 50, 80)),
        'CheckboxCheckmark': ('checkbox_checkmark_runtime', 'fit_checkbox_checkmark', lambda t: t['synthetic']()[1]),
        'ChevronPanel': ('chevron_panel_runtime', 'fit_chevron_panel', lambda t: t['synthetic']()[1]),
        'SineDiagram': ('sine_diagram_runtime', 'fit_sine_diagram', lambda t: render(t['INDEPENDENT'], 104, 88)),
        'StepDiagram': ('perception_diagram_family_seed', 'fit_step_diagram', lambda t: render(t['source'](), 110, 54)),
        'GradientTube': ('gradient_tube_runtime', 'fit_gradient_tube', lambda t: t['independent_raster'](30, 110)),
        'ZigzagPanel': ('zigzag_panel_runtime', 'fit_zigzag_panel', lambda t: t['synthetic']()),
        'ThreeWayValve': ('three_way_valve_runtime', 'fit_three_way_valve', lambda t: t['synthetic']()[1]),
        'SprayPanel': ('spray_panel_workbench', 'fit_spray_panel', lambda t: render(
            (ROOT/'tests/fixtures/spray_panel_workbench.svg').read_text(encoding='utf-8'), 40, 80)),
    }
    if name in fixtures:
        fixture, function, source = fixtures[name]
        data = reference(fixture)
        image, description = source(data), data['DESCRIPTION']
        def fit(pixels, text=description):
            h, w = pixels.shape[:2]
            return getattr(module, function)(w, h, description=text, image=pixels, render_fn=render,
                error_fn=lambda a,b: float(np.square(a.astype(float)-b).mean()))
        return module, image, fit
    if name == 'NestedPanel':
        image = render('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="40">'
            '<rect width="80" height="40" fill="#345599"/>'
            '<rect x="25" y="4" width="50" height="32" fill="#f5eeda"/></svg>', 80, 40)
        def fit(pixels, text='Rechteckfläche mit heller rechteckiger Innenfläche.'):
            return module.fit_nested_panel(80, 40, description=text, image=pixels, render_fn=render,
                error_fn=lambda a,b: float(np.square(a.astype(float)-b).mean()))
        return module, image, fit
    ir_fixtures = {'Pump': ('pump_runtime', 'fit_pump_geometry'),
                   'Checkmark': ('checkmark_disk_runtime', 'fit_checkmark_disk'),
                   'LabeledSquare': ('labeled_square_runtime', 'fit_labeled_square'),
                   'SquareStem': ('right_stem_square_runtime', 'fit_square_stem')}
    if name in ir_fixtures:
        fixture, function = ir_fixtures[name]
        data = reference(fixture)
        specimen = data['synthetic']()
        image = specimen[1] if isinstance(specimen, tuple) else specimen
        description = data['DESCRIPTION']
    elif name == 'InteriorMark':
        function = 'fit_rectilinear_interior_mark'
        description = reference('diagonal_square_kelle_runtime')['DESCRIPTION']
        ir = geometry.buildGeometryIrFromDescriptionImpl(description)
        ir[0].update(body_bbox=[.1,.1,.5,.75], connector=[[.6,.475],[.95,.475]], body_fill='#244ca0')
        svg = geometry.renderGeometryIrToSvgImpl(60, 40, ir).replace('</svg>',
            '<path d="M 15 10 H 28 V 13 H 23 V 28 H 20 V 13 H 15 Z" fill="#f4e6cc"/></svg>')
        image = render(svg, 60, 40)
    else:
        function = 'fit_triangle_stem'
        description = ('Gefülltes Dreieck, dessen Spitze nach oben zeigt. Unterhalb liegt mit kleinem Abstand '
            'ein schmaler senkrechter rechteckiger Stiel mit horizontalem Dunkel-Hell-Dunkel-Farbverlauf und heller Mitte.')
        image = render('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="64">'
            '<defs><linearGradient id="s"><stop stop-color="#555555"/><stop offset=".5" stop-color="#eeeeee"/>'
            '<stop offset="1" stop-color="#555555"/></linearGradient></defs>'
            '<path d="M 24 4 L 10 18 H 38 Z" fill="#5488a8" stroke="#777777" stroke-width=".5"/>'
            '<rect x="20" y="20" width="8" height="40" fill="url(#s)"/></svg>', 48, 64)
    def fit(pixels, text=description):
        h, w = pixels.shape[:2]
        seed = geometry.buildGeometryIrFromDescriptionImpl(text)
        if name == 'InteriorMark' and text == description:
            seed = ir
        kwargs = dict(image=pixels, render_fn=lambda value: render(
            geometry.renderGeometryIrToSvgImpl(w, h, value), w, h),
            error_fn=lambda raster: float(np.square(pixels.astype(float)-raster).mean()))
        if name in {'Pump', 'InteriorMark', 'SquareStem'}:
            kwargs['description'] = text
        return getattr(module, function)(seed, **kwargs)
    return module, image, fit


@pytest.mark.parametrize('model', MODELS)
@pytest.mark.parametrize('seed', [17, 18])
@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_native_model_has_an_independent_positive_and_impossible_negative(model, seed):
    _, image, fit = scenario(model)
    original = image.copy()
    session = ImageSearch(SearchPolicy(seconds=180, max_seconds=180), seed=seed, render_budget=16000)
    session.bind_reference(image)
    with image_search(session):
        result = fit(image)
    assert result is not None, model
    reports = ([stage['search_adapter'] for stage in result['stages'] if 'search_adapter' in stage] if model == 'SprayPanel'
               else [result['search_adapter']])
    assert reports and all(report['parameter_names'] and report['scope'] == 'intermediate' for report in reports)
    assert any(row['event'] == 'native_model_registration' for row in session.attempts)
    assert session.renderings <= 16000
    np.testing.assert_array_equal(image, original)
    assert fit(np.full_like(image, 255)) is None
    assert fit(image, 'Ein unbekanntes Objekt.') is None
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    blank = np.full_like(image, 255)
    supported = ModelSelection(blank, fit.__defaults__[0], render).attempt(model, lambda: fit(blank))
    unsupported = ModelSelection(image, 'Ein unbekanntes Objekt.', render).attempt(
        model, lambda: fit(image, 'Ein unbekanntes Objekt.'))
    assert supported.state == 'exhausted' and supported.reason == 'no_candidate'
    assert unsupported.state == 'unsupported' and unsupported.reason == 'description_not_supported'


@pytest.mark.parametrize('model', MODELS)
@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_each_native_model_really_measures_other_geometry_from_a_bad_start(model, monkeypatch):
    from src.iCCModules.imageCompositeConverterNativeRegistration import register_native
    module, image, fit = scenario(model)
    records = []
    class Checked(Exception):
        pass
    def inspect(parameters, best, measure, **kwargs):
        p = np.asarray(parameters, dtype=float)
        steps = np.asarray(kwargs['steps'], dtype=float)
        valid = kwargs.get('valid', lambda v: True)
        poor = None
        for factor in (3., -3., 1.5, -1.5, 1., -1., .5, -.5):
            for pattern in ([1.,1.,1.,1.], [1.,1.,-1.,-1.]):
                candidate = p.copy()
                count = min(4,len(p))
                candidate[:count] += factor*steps[:count]*pattern[:count]
                if valid(candidate):
                    measured = measure(candidate)
                    if measured is not None and not pixel_quality(image, measured[2])['passed']:
                        poor = candidate, measured
                        break
            if poor is not None:
                break
        assert poor is not None, (model, 'independent bad start must fail the unchanged pixel gate')
        def recording(v):
            measured = measure(v)
            if measured is not None:
                records.append(v.copy())
            return measured
        _, _, report = register_native(poor[0], poor[1], recording, **kwargs)
        assert report['measured'] >= 2, (model, report)
        assert len({tuple(np.round(v[:min(4,len(v))],6)) for v in records}) >= 2
        raise Checked
    monkeypatch.setattr(module, 'register_native', inspect)
    session = ImageSearch(SearchPolicy(seconds=180, max_seconds=180), seed=2**64-1, render_budget=16000)
    # This is an intermediate bad-start probe. A full-scene proof would
    # correctly close some models' measurement callbacks before fault injection.
    # The independent positive/comparison tests bind the real full reference.
    with image_search(session), pytest.raises(Checked):
        fit(image)
    assert not session.validated
