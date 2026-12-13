import pytest

from src.imageConverterTemplateTopology import TemplateTopology
from src.imageConverterDraftSearch import declared_program
from src.iCCModules.imageCompositeConverterSceneProgram import scene_program


START=('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40">'
       '<circle cx="35" cy="20" r="12" fill="none" stroke="gray"/></svg>')
COMPLETE=START.replace('</svg>',
    '<line x1="0" y1="20" x2="23" y2="20" stroke="gray"/>'
    '<text x="30" y="24" font-size="12">Q</text></svg>')


def test_partial_circle_start_allows_missing_shaft_and_label_to_be_added():
    guard=TemplateTopology(START,60,40)
    assert guard.shapes is not None
    assert not guard.error(COMPLETE)
    assert TemplateTopology(COMPLETE,60,40).error(START)


def test_adding_a_part_cannot_disconnect_an_existing_assembly():
    attached=START.replace('</svg>',
        '<line x1="0" y1="20" x2="23" y2="20" stroke="gray"/></svg>')
    detached=COMPLETE.replace('x2="23"','x2="18"')
    assert TemplateTopology(attached,60,40).error(detached)


@pytest.mark.parametrize('label',['Q','R','7'])
@pytest.mark.parametrize('direction',['links','rechts','oben','unten'])
def test_circle_label_and_shaft_direction_share_the_existing_scene_contract(label,direction):
    text=f'Kreisförmige Kelle mit Griff gegen {direction}. Im Kreis ist "{label}" geschrieben.'
    program=scene_program(text)
    assert program is not None
    assert sorted(o['kind'] for o in program['objects'])==['circle','line','text']
    assert next(o['label'] for o in program['objects'] if o['kind']=='text')==label
    assert {r['kind'] for r in program['relations']} >= {'inside','attached'}
    attached=next(r for r in program['relations'] if r['kind']=='attached')
    assert attached['direction'] is not None
    declared=declared_program(text)
    assert declared is not None
    assert {r['kind'] for r in declared['relations']} >= {'inside','attached'}
