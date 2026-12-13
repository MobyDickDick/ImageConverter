from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterDraftSearch import native_neighbor
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry,mentions
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions


def test_sheared_quadrilateral_remains_visible_without_becoming_a_rectangle():
    svg=('<svg width="80" height="80"><g transform="matrix(1 .2 .4 1 3 2)">'
         '<rect x="5" y="5" width="20" height="20" stroke="gray" fill="none"/>'
         '<line x1="15" y1="25" x2="15" y2="40" stroke="gray" stroke-width="4"/>'
         '</g></svg>')
    shapes=native_scene_geometry(svg)
    assert len(shapes)==2
    assert shapes[0]['kinds']=={'polygon'}
    assert TemplateTopology(svg,80,80).error(svg.replace('y1="25"','y1="26.5"'))


@pytest.mark.parametrize('seed',[17,18,29])
def test_broad_native_moves_preserve_the_whole_connected_assembly(seed):
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="40">'
         '<defs/><rect width="60" height="40" fill="white" data-role="background"/>'
         '<circle cx="15" cy="20" r="8" fill="silver" stroke="gray"/>'
         '<line x1="23" y1="20" x2="35" y2="20" stroke="gray"/>'
         '<rect x="35" y="14" width="12" height="12" fill="none" stroke="gray"/></svg>')
    changed=native_neighbor(svg,1,broad=True,rng=np.random.default_rng(seed))
    assert changed and changed!=svg
    assert not TemplateTopology(svg,60,40).error(changed)
    root=ET.fromstring(changed)
    assert root.find('{*}rect').get('transform') is None
    group=root.find('{*}g')
    assert len(group)==3
    assert len(native_scene_geometry(changed,ignore_canvas_background=True))==3


def test_normalized_modifier_retains_the_original_reference_evidence():
    text='Zwei Dreiecke. Der Mittelpunkt der zwei gleichschnkligen Dreiecke.'
    reference=next(m for m in mentions(text) if m['reference'] and m['count']==2)
    assert 'gleichschenkligen' in reference['attributes']
    assert 'gleichschnkligen' in reference['evidence']['text']
    assert text[reference['evidence']['start']:reference['evidence']['end']]==reference['evidence']['text']
    assert description_assertions(text)['objects']=={'triangle':2}
