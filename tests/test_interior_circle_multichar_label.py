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
