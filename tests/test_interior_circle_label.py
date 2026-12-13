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
