"""The actual circle/triangle description must allow template refinement."""
from pathlib import Path

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.imageConverterSample import refine

DESCRIPTION = ('Kreis mit grauem Rand und hellgrauem Hintergrund. Im Kreis eingeschrieben '
               'ist ein dunkelgraues Dreieck, welches den Kreisrand mit den Spitzen berührt. '
               'Die rechte Seite des Dreiecks ist senkrecht. Die Form ist symmetrisch '
               'bezüglich einer horizontalenSymmetrieebene.')
SAMPLE = '''<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="19" fill="#e6e6e6" stroke="#808080" stroke-width="1.4"/>
<path d="M 1,20 29.5,3.545 v 32.91 z" fill="none" stroke="#808080" stroke-width="1.4"/>
</svg>'''


def test_relative_clause_compiles_triangle_rim_contact():
    assertions = description_assertions(DESCRIPTION)
    validate_svg_assertions(SAMPLE, assertions)
    validate_svg_assertions(SAMPLE.replace('29.5,3.545', '30,3.545'), assertions)
    detached = SAMPLE.replace('M 1,20 29.5,3.545 v 32.91', 'M 8,20 26,10 v 20')
    with pytest.raises(ValueError):
        validate_svg_assertions(detached, assertions)


@pytest.mark.parametrize('ry,valid', [(18.58252, True), (16, False)])
def test_separate_fill_counts_with_its_circle_rim_only_when_it_meets_the_ink(ry, valid):
    svg = SAMPLE.replace('<circle cx="20"',
        f'<ellipse cx="-20" cy="20" rx="19" ry="{ry}" fill="#e6e6e6" transform="scale(-1,1)"/>'
        '<circle fill="none" cx="20"').replace('fill="none" cx="20" cy="20" r="19" fill="#e6e6e6"',
                                              'fill="none" cx="20" cy="20" r="19"')
    if valid:
        validate_svg_assertions(svg, description_assertions(DESCRIPTION))
    else:
        with pytest.raises(ValueError, match='logical_object_count'):
            validate_svg_assertions(svg, description_assertions(DESCRIPTION))


def test_actual_medium_raster_refines_larger_coordinate_template(tmp_path):
    source = Path(__file__).resolve().parents[1]/'artifacts/images_to_convert/AC0304_M_sia.jpg'
    sample = tmp_path/'sample.svg'
    sample.write_bytes((source.parents[1]/'samples/AC0304_L_sia.svg').read_bytes())
    output = tmp_path/'result.svg'
    report = refine(source, sample, output, DESCRIPTION, 60, seed=304)
    assert not report.get('restarted_from_description')
    assert not report.get('description_error')
    assert report['final_mse'] < report['initial_mse']
    assert report['final_quality']['passed']
    validate_svg_assertions(output.read_text(encoding='utf-8'), description_assertions(DESCRIPTION))


def test_local_model_maps_template_viewbox_to_source_pixels():
    import time
    from types import SimpleNamespace
    import numpy as np
    from src.imageConverterSampleCircleTriangle import fit_template
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    candidates = []
    fit_template(SAMPLE,60,60,lambda svg: candidates.append(svg) or 0.,
                 deadline=time.monotonic()+.2,session=SimpleNamespace(reason=lambda:None))
    assert candidates
    circle = next(s for s in native_scene_geometry(candidates[0]) if 'circle' in s['kinds'])
    assert np.allclose(circle['center'],[30,30])
    assert circle['radius'] == 28.5


REPORTED_DESCRIPTION = (
    'Kresi mit grauem Rand und rotem Hintergrund. Im Kreis eingeschrieben ist ein '
    'Dreieck mit weissem Rand ohne Hintergrund mit einer Ecke nach oben. '
    'Die untere Seite ist waagerecht. Die Form ist symmetrisch bezüglich einer '
    'vertikalen Symmetrieachse.')
RED_SAMPLE = ('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60">'
              '<circle cx="30" cy="30" r="28" fill="#e31543" stroke="#808080" stroke-width="2"/>'
              '<polygon points="30,2 5.7513,44 54.2487,44" fill="none" stroke="#ffffff" stroke-width="2"/>'
              '</svg>')


def test_reported_wording_compiles_circle_outline_and_inscription():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    from src.iCCModules import imageCompositeConverterGeometryIr as geometry
    assertions = description_assertions(REPORTED_DESCRIPTION)
    assert assertions['objects'] == dict(circle=1, triangle=1)
    assert any(r['kind'] == 'vertices_on_circle'
               for r in assertions['description_scene']['relations'])
    validate_svg_assertions(RED_SAMPLE, assertions)
    elements = geometry.buildGeometryIrFromDescriptionImpl(REPORTED_DESCRIPTION)
    triangle = next(e for e in elements if e['kind'] == 'PumpTriangleGlyph')
    assert triangle['fill'] == 'none' and triangle['stroke'] == '#ffffff'
    assert min(triangle['points'], key=lambda p: p[1])[0] == .5
    assert normalize_description('Beschriftung "Kresi ohne Hintergrund".') == 'Beschriftung "Kresi ohne Hintergrund".'


@pytest.mark.parametrize('fault', ['collapsed', 'filled', 'red_stroke', 'invisible', 'detached'])
def test_reported_description_rejects_lost_triangle(fault):
    svg = RED_SAMPLE
    if fault == 'collapsed':
        svg = svg.replace('30,2 5.7513,44 54.2487,44', '30,18 22,17 38,17')
    elif fault == 'detached':
        svg = svg.replace('30,2 5.7513,44 54.2487,44', '30,12 14.4115,39 45.5885,39')
    elif fault == 'filled':
        svg = svg.replace('fill="none"', 'fill="#e31543"')
    elif fault == 'red_stroke':
        svg = svg.replace('stroke="#ffffff"', 'stroke="#df3f66"')
    else:
        svg = svg.replace('stroke="#ffffff"', 'stroke="#ffffff" stroke-opacity="0"')
    with pytest.raises(ValueError):
        validate_svg_assertions(svg, description_assertions(REPORTED_DESCRIPTION))


def test_colored_template_proposes_native_circle_and_visible_triangle(monkeypatch):
    import time
    from types import SimpleNamespace
    import numpy as np
    from src.imageConverterSampleCircleTriangle import fit_template
    from src.iCCModules import imageCompositeConverterFallbackCurves as optimizer
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    # Inspect proposals without running the optimizer or rendering pixels.
    monkeypatch.setattr(optimizer, '_simplex', lambda *args, **kwargs: None)
    candidates = []
    fit_template(RED_SAMPLE, 60, 60, lambda svg: candidates.append(svg) or 0.,
                 deadline=time.monotonic()+30, session=SimpleNamespace(reason=lambda:None))
    assert candidates
    for svg in candidates:
        validate_svg_assertions(svg, description_assertions(REPORTED_DESCRIPTION))
        circle = next(s for s in native_scene_geometry(svg) if s['kinds'] == {'circle'})
        assert circle['paint']['fill'] == '#e31543'


def test_triangle_outline_projection_preserves_filled_circle():
    import numpy as np
    from src.iCCModules.imageCompositeConverterSceneProgram import scene_program, program_svg, STRIDE
    program = scene_program('Ein Kreis und ein Dreieck mit weissem Rand ohne Hintergrund.')
    assert program is not None
    params = np.full((2, STRIDE), .5)
    params[:, 15] = .5
    from xml.etree import ElementTree as ET
    root = ET.fromstring(program_svg(program, params, 60, 60))
    assert root.find('{*}circle').get('fill') != 'none'
    triangle = root.find('{*}polygon')
    assert triangle.get('fill') == 'none'
    assert triangle.get('stroke') == '#ffffff'
