"""Prepared regressions for directional circle contacts and native exploration."""
import math
import time
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations
from src.iCCModules.imageCompositeConverterSceneConstraints import directional_circle_contact
from src.imageConverterDraftSearch import declared_program, native_neighbor


DESCRIPTION = ('Grauer Kreis mit dunkler Kontur und horizontal lesbarem Text "rF". '
               'Es gibt eine Linie, welche durch den Kreis von oben berührt und auf der '
               'Symmetriechase des Kreis liegt.')


@pytest.mark.parametrize('direction,angle', [('oben',-math.pi/2),('unten',math.pi/2),
                                           ('links',math.pi),('rechts',0.)])
@pytest.mark.parametrize('axis', ['Symmetriechase des Kreis', 'Symmetrieachse des Kreises'])
def test_directional_circle_contact_compiles_with_source_evidence(direction, angle, axis):
    description = DESCRIPTION.replace('von oben', 'von '+direction).replace('Symmetriechase des Kreis',axis)
    scene = description_assertions(description)['description_scene']
    assert scene['uncompiled_relations']==[]
    attached = next(r for r in scene['relations'] if r['kind']=='attached')
    assert attached['direction']==angle
    assert any(r['kind']=='axial' and r['objects']==attached['objects'] for r in scene['relations'])
    assert scene['symmetry_axes']==[]  # The writing must remain readable, not mirrored.
    for evidence in attached['evidence']:
        assert description[evidence['start']:evidence['end']]==evidence['text']
    program = declared_program(description)
    assert program is not None and program['relation_support']=='bounded'
    assert any(r['kind']=='attached' and r['direction']==angle for r in program['relations'])


def test_directional_circle_contact_rejects_wrong_attachment_geometry():
    scene = description_assertions(DESCRIPTION)['description_scene']
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="50">'
           '<circle cx="20" cy="30" r="10" fill="#ddd" stroke="#777"/>'
           '<line x1="20" y1="20" x2="20" y2="0" stroke="#777"/>'
           '<text x="20" y="32" font-size="8">rF</text></svg>')
    validate_scene_relations(svg,scene)
    with pytest.raises(ValueError):
        validate_scene_relations(svg.replace('x1="20"','x1="25"'),scene)


@pytest.mark.parametrize('change', [
    lambda s:s.replace('von oben berührt','von oben nicht berührt'),
    lambda s:s.replace('eine Linie','zwei Linien'),
    lambda s:s+' Die Linie berührt ein Quadrat.',
])
def test_directional_circle_contact_preserves_unknown_or_ambiguous_claims(change):
    scene = description_assertions(change(DESCRIPTION))['description_scene']
    assert scene['uncompiled_relations'] or scene['issues']


def test_directional_circle_contact_does_not_choose_between_multiple_parents():
    objects = [dict(id='a',kind='circle'),dict(id='b',kind='circle'),dict(id='c',kind='line')]
    assert directional_circle_contact(DESCRIPTION,objects)==[]


def test_broad_native_deformation_changes_children_inside_existing_groups():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="80">'
           '<rect width="60" height="80" fill="#ffffff"/>'
           '<g data-native-exploration="1" transform="translate(1 2)">'
           '<circle cx="30" cy="45" r="20" fill="#dddddd"/>'
           '<text x="30" y="48" font-size="14" fill="#444444">rF</text></g></svg>')
    original = ET.fromstring(svg)
    changed_geometry = set()
    rng = np.random.default_rng(2026)
    for turn in range(80):
        root = ET.fromstring(native_neighbor(svg,turn,grayscale=True,rng=rng,broad=True,deform=True))
        assert root[0].attrib==original[0].attrib
        assert root[1].attrib==original[1].attrib
        assert [n.tag for n in root.iter()]==[n.tag for n in original.iter()]
        assert root[1][1].text=='rF'
        for index,attrs in [(0,('cx','cy','r')),(1,('x','y','font-size'))]:
            if any(root[1][index].get(attr)!=original[1][index].get(attr) for attr in attrs):
                changed_geometry.add(index)
    assert changed_geometry=={0,1}


def test_free_search_reports_start_before_building_initial_geometry(monkeypatch):
    from src import imageConverterDraftSearch as draft
    events = []

    class StopAtGeometry(Exception):
        pass

    def build(*args):
        assert events[-1]['phase']=='initial_geometry'
        assert events[-1]['evaluations']==0
        raise StopAtGeometry

    monkeypatch.setattr(draft,'hypotheses',build)
    with pytest.raises(StopAtGeometry):
        draft.search(np.full((50,40,3),255,dtype=np.uint8),DESCRIPTION,
                     deadline=time.time()+60,seed=17,consider=lambda *args:None,progress=events.append)
