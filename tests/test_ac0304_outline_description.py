"""The reported green disk must declare its complete interior topology."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET

import pytest

from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('catalog', ['descriptions', 'images_to_convert'])
def test_catalog_preserves_leftward_triangle_outline(catalog):
    mapping = loadDescriptionMappingImpl(
        str(ROOT / 'artifacts' / catalog / 'Finale_Wurzelformen_V3.xml'),
        get_base_name_from_file_fn=getBaseNameFromFileImpl,
    )
    description = mapping['AC0304_2L_sia'].casefold().replace('ß', 'ss')
    # Check the visual contract, allowing both Swiss and German spelling and
    # either a filled-circle description or a circle-background description.
    assert 'kreis' in description and 'grün' in description
    assert re.search(r'grau\w* (?:rand|kontur)', description)
    assert re.search(r'weiss\w* dreieck', description)
    # The current photograph has its point on the left and a vertical right
    # edge. Keep the separate downward synthetic-IR case independent below.
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    assertions = description_assertions(description)
    assert assertions['objects'] == {'circle': 1, 'triangle': 1}
    assert assertions['objects_complete']
    assert any(p['kind'] == 'triangle' and p.get('fill') == 'outline'
               for p in assertions['scoped_paint'])
    assert re.search(r'rechte seite[^.]*senkrecht', description)
    assert re.search(r'spitzen[^.]*berühren[^.]*kreisrand', description)
    axes = assertions['description_scene']['symmetry_axes']
    assert axes and {axis['direction'] for axis in axes} == {'horizontal'}
    assert 'wie ac' not in description
    assert 'weisser kreis' not in description


def test_outline_triangle_ir_is_inside_circle_and_points_down():
    from src.iCCModules import imageCompositeConverterGeometryIr as geometry
    description = ('Ein grüner Kreis mit grauem Rand enthält ein weisses Dreieck '
                   'ohne Füllung, dessen Spitze nach unten zeigt.')
    elements = geometry.buildGeometryIrFromDescriptionImpl(description)
    assert [e['kind'] for e in elements] == ['CircleBackground', 'PumpTriangleGlyph']
    circle, triangle = elements
    assert triangle['circle_ref'] == circle['id']
    assert triangle['fill'] == 'none'
    assert triangle['stroke'] == '#ffffff'
    points = triangle['points']
    assert max(points, key=lambda p: p[1])[0] == .5
    svg = ET.fromstring(geometry.renderGeometryIrToSvgImpl(80, 80, elements))
    polygon = svg.find('{http://www.w3.org/2000/svg}polygon')
    assert polygon is not None and polygon.get('fill') == 'none'
    assert float(polygon.get('stroke-width')) > 0
    assert 'Gradient' not in ET.tostring(svg, encoding='unicode')


def test_reported_outline_registers_from_raster_without_filename(monkeypatch):
    import cv2
    from test_pump_runtime import render
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from tools.review_conversion_quality import normalized_mse

    mapping = loadDescriptionMappingImpl(
        str(ROOT / 'artifacts/descriptions/Finale_Wurzelformen_V3.xml'),
        get_base_name_from_file_fn=getBaseNameFromFileImpl,
    )
    image = cv2.imread(str(ROOT / 'artifacts/images_to_convert/AC0304_2L_sia.jpg'))
    assert image is not None
    attempts, logs = [], []
    params = {'mode': 'non_composite'}
    result = runtime.runNonCompositeIterationImpl(
        mode='non_composite', params=params, stripe_strategy=None,
        semantic_mode_visual_override=False, width=80, height=80,
        base_name='anonymous_outline', description=mapping['AC0304_2L_sia'],
        perc_img=image, img_path='anonymous_outline.jpg', print_fn=lambda *args: None,
        render_embedded_raster_svg_fn=lambda path: pytest.fail('must not embed raster'),
        build_gradient_stripe_svg_fn=lambda *args, **kwargs: None,
        build_gradient_stripe_validation_log_lines_fn=lambda **kwargs: [],
        write_validation_log_fn=logs.append, render_svg_to_numpy_fn=render,
        record_render_failure_fn=lambda *args, **kwargs: None,
        write_attempt_artifacts_fn=lambda svg, raster: attempts.append((svg, raster)),
        calculate_error_fn=lambda target, raster: normalized_mse(target, raster)[0],
    )
    assert result is not None
    assert params['model_selection']['selected_model'] == 'description_circle_triangle_outline'
    assert params['model_selection']['state'] == 'passed'
    svg, raster = attempts[-1]
    node = ET.fromstring(svg)
    polygon = node.find('{http://www.w3.org/2000/svg}polygon')
    assert polygon is not None and polygon.get('fill') == 'none'
    assert normalized_mse(image, raster)[1] < .01


@pytest.mark.parametrize('points,accepted', [
    ('50,90 18,26 82,26', True),
    ('50,75 30,35 70,35', False),
    ('150,90 118,26 182,26', False),
])
def test_triangle_vertex_contact_rejects_inset_and_external_triangle(points, accepted):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
        description_assertions, validate_svg_assertions,
    )
    description = ('Ein Kreis enthält ein Dreieck. '
                   'Die Spitzen des Dreiecks berühren den Kreisrand.')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
           '<ellipse cx="50" cy="50" rx="40" ry="40" fill="green"/>'
           f'<polygon points="{points}" fill="none" stroke="white"/></svg>')
    if accepted:
        validate_svg_assertions(svg, description_assertions(description))
    else:
        with pytest.raises(ValueError):
            validate_svg_assertions(svg, description_assertions(description))
