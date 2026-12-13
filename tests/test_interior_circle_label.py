"""Interior writing must retain both the label and the attached handle."""
import math

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import scene_program


@pytest.mark.parametrize('sentence', [
    'In den Kreis ist ein "M" hineingeschrieben.',
    'Im Kreis ist der Buchstabe "M" geschrieben.',
])
def test_interior_writing_preserves_label_and_upward_handle(sentence):
    description = 'Kreisrunde Kelle mit Griff nach oben. ' + sentence
    assertions = description_assertions(description)
    assert assertions['labels'] == ['M']
    assert assertions['objects'] == dict(circle=1, line=1, text=1)
    program = scene_program(description)
    assert program is not None
    assert [(obj['kind'], obj.get('label')) for obj in program['objects']] == [
        ('circle', None), ('line', None), ('text', 'M'),
    ]
    assert dict(kind='inside', objects=['circle_0', 'label_0']) in program['relations']
    assert dict(kind='attached', objects=['circle_0', 'line_0'],
                direction=-math.pi / 2) in program['relations']


def test_catalog_ac1003_m_description_preserves_label_and_handle():
    from pathlib import Path
    import xml.etree.ElementTree as ET
    from src.imageConverterDraftSearch import declared_program

    root = Path(__file__).resolve().parents[1]
    for relative in ('artifacts/images_to_convert/Finale_Wurzelformen_V3.xml',
                     'artifacts/descriptions/Finale_Wurzelformen_V3.xml'):
        node = next(n for n in ET.parse(root / relative).iter('bild')
                    if n.text == 'AC1003_M.jpg')
        description = node.attrib['beschreibung']
        assertions = description_assertions(description)
        assert assertions['labels'] == ['M']
        program = declared_program(description)
        assert program is not None
        assert any(o.get('label') == 'M' for o in program['objects'])
        assert any(r['kind'] == 'attached' and r['direction'] == -math.pi / 2
                   for r in program['relations'])


@pytest.mark.parametrize('ending', ['hineingeschrieben', 'hineingschrieben'])
def test_interior_writing_normalizes_catalog_typo(ending):
    description = f'Kreisrunde Kelle mit Griff nach oben. In den Kreis ist ein "M" {ending}.'
    assert description_assertions(description)['labels'] == ['M']
    assert any(o.get('label') == 'M' for o in scene_program(description)['objects'])


def test_real_ac1003_m_raster_has_letter_and_upward_handle():
    from pathlib import Path
    import cv2
    import numpy as np
    import xml.etree.ElementTree as ET
    from src.iCCModules.imageCompositeConverterLabeledDisk import fit_labeled_disk
    from tools.run_plan_b_variations import render, measure_quality

    root = Path(__file__).resolve().parents[1]
    image = cv2.imread(str(root / 'artifacts/images_to_convert/AC1003_M.jpg'))
    description = next(n.get('beschreibung') for n in ET.parse(
        root / 'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
        if n.text == 'AC1003_M.jpg')
    h, w = image.shape[:2]
    result = fit_labeled_disk(w, h, description=description, image=image, render_fn=render,
        error_fn=lambda a,b: float(np.mean(np.abs(a.astype(float)-b.astype(float)))))
    assert result is not None
    assert measure_quality(image, result['svg'])['satisfactory']
    svg = ET.fromstring(result['svg'])
    circle = svg.find('{*}circle')
    line = svg.find('{*}line')
    assert svg.find('{*}text').text == 'M'
    assert float(line.get('x1')) == float(line.get('x2'))
    assert float(line.get('y2')) < float(line.get('y1')) < float(circle.get('cy'))
    assert abs(float(line.get('y1')) - (float(circle.get('cy')) - float(circle.get('r')))) < .001
