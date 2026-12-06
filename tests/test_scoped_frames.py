"""Prepared native frame relationships; no raster search or benchmark."""
import copy
from xml.etree import ElementTree as ET

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry,rebind_inherited_scene
from src.iCCModules.imageCompositeConverterScopedFrames import KIND,validate_parallel_frames

DESCRIPTION=('Ein äusseres Rechteck mit grauer Kontur bildet das Gehäuse. '
             'Darin steht ein ungefülltes Rechteck mit gestrichelter Kontur. '
             'Es verläuft parallel zur äusseren Gehäusekontur und hält oben, unten und rechts einen kleinen Abstand zu ihr.')


def scene(inner='',outer=True,transform=''):
    body=('<rect x="0" y="0" width="100" height="100" fill="#ddd" stroke="#666"/>' if outer else '')
    inside=(inner or '<rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="0 0 100 100">'
            f'<g transform="{transform}">'+body+inside+'</g></svg>')


@pytest.mark.parametrize('spelling',['äusseren','äußeren'])
@pytest.mark.parametrize('pronoun',['Es','Das innere Rechteck'])
def test_the_immediate_dashed_rectangle_reference_has_original_evidence(spelling,pronoun):
    text=DESCRIPTION.replace('Es verläuft',pronoun+' verläuft').replace('äusseren',spelling)
    assertions=description_assertions(text)
    contract=assertions['description_scene']
    assert 'parallel' not in contract['uncompiled_relations']
    claims=contract['native_relations']
    assert len(claims)==1 and claims[0]['kind']==KIND
    for evidence in claims[0]['evidence']:
        assert text[evidence['start']:evidence['end']]==evidence['text']
    validate_svg_assertions(scene(),assertions)


@pytest.mark.parametrize('transform',['','translate(7 3) rotate(17)','translate(3 4) scale(1.5 .8)'])
def test_parallel_frames_are_checked_in_displayed_geometry_without_ids(transform):
    claims=description_assertions(DESCRIPTION)['description_scene']['native_relations']
    validate_parallel_frames(scene(transform=transform),claims)


@pytest.mark.parametrize('inner',[
    '<rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2" transform="rotate(8 35 45)"/>',
    '<rect x="90" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/>',
    '<rect x="80" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/>',
    '<rect x="25" y="10" width="20" height="70" fill="none" stroke="#777"/>',
    '<rect x="25" y="10" width="20" height="70" fill="#aaa" stroke="#777" stroke-dasharray="3 2"/>',
    '<rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2" visibility="hidden"/>',
    '<g opacity="0"><rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/></g>',
    '<g display="none"><rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/></g>',
    '<rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-opacity="0" stroke-dasharray="3 2"/>',
    '<defs><rect x="25" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/></defs>',
])
def test_wrong_or_hidden_inner_frames_cannot_supply_the_relation(inner):
    assertions=description_assertions(DESCRIPTION)
    with pytest.raises(ValueError,match='parallel_frame'):
        validate_parallel_frames(scene(inner),assertions['description_scene']['native_relations'])
    with pytest.raises(ValueError):
        validate_known_geometry(scene(inner),assertions)


def test_an_inner_frame_cannot_replace_a_missing_outer_housing():
    claims=description_assertions(DESCRIPTION)['description_scene']['native_relations']
    with pytest.raises(ValueError,match='parallel_frame'):
        validate_parallel_frames(scene(outer=False),claims)


def test_group_paint_is_inherited_and_only_the_named_clearances_are_required():
    inner=('<g fill="none" stroke="#555" stroke-dasharray="2,1">'
           '<rect x="0" y="10" width="20" height="70"/></g>')
    validate_svg_assertions(scene(inner),description_assertions(DESCRIPTION))


@pytest.mark.parametrize('points',['100,100 100,0 0,0 0,100','100,0 100,100 0,100 0,0'])
def test_frame_roles_do_not_depend_on_polygon_vertex_order(points):
    content=scene('<rect x="0" y="10" width="20" height="70" fill="none" stroke="#777" stroke-dasharray="3 2"/>')
    root=ET.fromstring(content)
    outer=list(root[0])[0]
    outer.tag='{http://www.w3.org/2000/svg}polygon'
    outer.attrib=dict(points=points,fill='#ddd',stroke='#666')
    validate_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(DESCRIPTION))


@pytest.mark.parametrize('change',[
    lambda text:text.replace('ungefülltes','gefülltes'),
    lambda text:text.replace('gestrichelter','durchgezogener'),
    lambda text:text.replace('Es verläuft','Es verläuft nicht'),
    lambda text:text.replace('Es verläuft','Eine andere Form steht daneben. Es verläuft'),
    lambda text:text.replace('gestrichelter Kontur.','gestrichelter Kontur neben einer Raute.'),
    lambda text:text+' Die Linien sind ebenfalls parallel.',
])
def test_unresolved_or_additional_parallel_claims_are_not_silently_removed(change):
    assertions=description_assertions(change(DESCRIPTION))
    assert 'parallel' in assertions['description_scene']['uncompiled_relations']
    with pytest.raises(ValueError,match='uncompiled_relations'):
        validate_svg_assertions(scene(),assertions)


def test_the_known_frame_relation_still_applies_with_an_unknown_additional_relation():
    assertions=description_assertions(DESCRIPTION+' Die Linien sind ebenfalls parallel.')
    validate_known_geometry(scene(),assertions)
    broken=scene().replace('x="25"','x="90"')
    with pytest.raises(ValueError,match='parallel_frame'):
        validate_known_geometry(broken,assertions)


def test_the_frame_relation_survives_alias_inheritance_and_keeps_source_evidence():
    parent=description_assertions(DESCRIPTION)
    assertions=copy.deepcopy(parent)
    assertions['description_scene']=rebind_inherited_scene('Andere Grautöne.',assertions,parent)
    inherited=assertions['description_scene']['native_relations']
    assert inherited and inherited[0]['evidence'][0]['source_sha256']==parent['description_scene']['source']['sha256']
    validate_known_geometry(scene(),assertions)
    changed=dict(assertions,objects=dict(rect=3))
    contract=rebind_inherited_scene('Ein weiteres Rechteck.',changed,parent)
    assert 'parallel' in contract['uncompiled_relations']


def test_only_a_proven_redundant_viewport_clip_can_be_ignored():
    claims=description_assertions(DESCRIPTION)['description_scene']['native_relations']
    root=ET.fromstring(scene())
    definitions=ET.SubElement(root,'defs')
    clip=ET.SubElement(definitions,'clipPath',id='viewport')
    area=ET.SubElement(clip,'rect',x='0',y='0',width='100',height='100')
    root.set('clip-path','url(#viewport)')
    validate_parallel_frames(ET.tostring(root,encoding='unicode'),claims)
    area.set('width','99')
    with pytest.raises(ValueError,match='unsupported_parallel_frame_clip'):
        validate_parallel_frames(ET.tostring(root,encoding='unicode'),claims)
