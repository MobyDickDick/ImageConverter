"""Interior writing declares the complete label, including mixed case."""
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    DescriptionRejected, description_assertions, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterSceneProgram import scene_program


@pytest.mark.parametrize('label', ['rH', 'AB', 'x2'])
def test_interior_circle_writing_preserves_multichar_label(label):
    description = f'Kreisrunde Kelle mit Griff nach rechts. Im Inneren des Kreises ist "{label}" geschrieben.'
    assertions = description_assertions(description)
    assert assertions['labels'] == [label]
    assert assertions['objects'] == dict(circle=1, line=1, text=1)
    program = scene_program(description)
    assert program is not None
    assert any(o.get('label') == label for o in program['objects'])
    assert dict(kind='inside', objects=['circle_0', 'label_0']) in program['relations']
    assert dict(kind='attached', objects=['circle_0', 'line_0'], direction=0.) in program['relations']


def test_catalog_ac0849_m_requires_label_in_saved_candidate():
    root = Path(__file__).resolve().parents[1]
    missing_label = '<svg xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="8"/><line x1="18" y1="10" x2="30" y2="10"/></svg>'
    for relative in ('artifacts/images_to_convert/Finale_Wurzelformen_V3.xml',
                     'artifacts/descriptions/Finale_Wurzelformen_V3.xml'):
        node = next(n for n in ET.parse(root / relative).iter('bild')
                    if n.text == 'AC0849_M.jpg')
        assertions = description_assertions(node.attrib['beschreibung'])
        assert assertions['labels'] == ['rH']
        assert assertions['objects']['text'] == 1
        with pytest.raises(DescriptionRejected):
            validate_svg_assertions(missing_label, assertions)


def test_real_ac0849_m_raster_preserves_label_and_right_stem():
    import cv2
    import numpy as np
    from src.iCCModules.imageCompositeConverterPrimitiveAssembly import fit_primitive_assembly
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
    from tools.run_plan_b_variations import render, measure_quality

    root = Path(__file__).resolve().parents[1]
    image = cv2.imread(str(root / 'artifacts/images_to_convert/AC0849_M.jpg'))
    description = next(n.get('beschreibung') for n in ET.parse(
        root / 'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
        if n.text == 'AC0849_M.jpg')
    h, w = image.shape[:2]
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
    session = ImageSearch(SearchPolicy(), seed=73056869, render_budget=4096)
    session.bind_reference(image)
    with image_search(session):
        result = fit_primitive_assembly(w, h, description=description, image=image, render_fn=render,
            error_fn=lambda a, b: float(np.mean(np.abs(a.astype(float)-b.astype(float)))))
    assert result is not None
    assert measure_quality(image, result['svg'])['satisfactory']
    validate_svg_assertions(result['svg'], description_assertions(description))
    svg = ET.fromstring(result['svg'])
    circle, line = svg.find('{*}circle'), svg.find('{*}line')
    assert svg.find('{*}text').text == 'rH'
    assert float(line.get('y1')) == float(line.get('y2'))
    assert float(line.get('x2')) > float(line.get('x1')) > float(circle.get('cx'))
    assert abs(float(line.get('x1')) - float(circle.get('cx')) - float(circle.get('r'))) < .001
    assert fit_primitive_assembly(w, h, description=description+' Ein Dreieck.', image=image,
        render_fn=render, error_fn=lambda a, b: 0.) is None
