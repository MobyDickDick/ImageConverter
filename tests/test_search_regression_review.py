"""Prepared collateral regressions; no image renderers or conversion workers."""
from copy import deepcopy
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from test_ac0301_search_path import DESCRIPTION
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterSceneConstraints import strict_declared_scene_program
from src.iCCModules.imageCompositeConverterScopedPaint import scoped_paint_claims
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg
from src.imageConverterParameterSpace import active_fields


@pytest.mark.parametrize('payload', ['native_relations','native_hollow_cross'])
def test_specialized_native_topology_does_not_get_rerouted_to_a_generic_constructor(payload):
    assertions=deepcopy(description_assertions(DESCRIPTION))
    assertions['description_scene'][payload]=[dict(kind='specialized_frame')] if payload=='native_relations' else 'diamond'
    assert strict_declared_scene_program(DESCRIPTION,assertions) is None


@pytest.mark.parametrize('contract',['two_way_valve','three_wing_valve','partitioned_rhombus',
                                     'symmetric_circle_lines','anchor_relations','svg_component_description'])
def test_dedicated_form_contract_keeps_its_existing_dispatch(contract):
    assertions=deepcopy(description_assertions(DESCRIPTION))
    assertions[contract]=dict(required=True)
    assert strict_declared_scene_program(DESCRIPTION,assertions) is None


def test_a_validated_inside_relation_is_not_mistaken_for_a_projectable_relation():
    assertions=deepcopy(description_assertions(DESCRIPTION))
    assertions['description_scene']['relations']=[dict(kind='inside',objects=['circle_0','triangle_0'])]
    assert strict_declared_scene_program(DESCRIPTION,assertions) is None


@pytest.mark.parametrize('wording', ['ein kreis ohne grauen rand.',
                                    'ein kreis mit keinem weissen rand.',
                                    'ein kreis ohne roten hintergrund.',
                                    'ein kreis hat keine rote füllung.'])
def test_negated_paint_does_not_create_the_opposite_positive_requirement(wording):
    claims,_=scoped_paint_claims(wording)
    assert not any(c.get('white_stroke') or c.get('stroke_family') or c.get('fill_family') for c in claims)
    assert not any(c.get('fill')=='filled' for c in claims)


def test_drawing_order_does_not_move_outline_and_fill_between_two_circles():
    claims,_=scoped_paint_claims('ein kreis ohne füllung und ein gefüllter kreis.')
    program=dict(objects=[dict(id='circle_1',kind='circle'),dict(id='circle_0',kind='circle')],
                 relations=[],paint_claims=claims,outline=False,no_gradient=True)
    values=np.full((2,STRIDE),.5)
    values[:,0]=[.75,.25]
    values[:,2:4]=.25
    root=ET.fromstring(program_svg(program,values,100,100))
    nodes={node.get('id'):node for node in root.findall('{*}circle')}
    assert nodes['circle_0'].get('fill')=='none'
    assert nodes['circle_1'].get('fill')!='none'
    fields=active_fields(program,False)
    assert 6 in fields[0] and 6 not in fields[1]


def test_unconstrained_other_shapes_keep_their_color_and_stroke_fields():
    for kind in ['rect','square','rhombus','ellipse','triangle']:
        program=dict(objects=[dict(id=kind+'_0',kind=kind)],relations=[],paint_claims=[],
                     outline=False,no_gradient=False)
        fields=active_fields(program,False)[0]
        assert {5,6,7,8,9,10,11,12,13,14,15,16}.issubset(fields)



@pytest.mark.parametrize('color',['grünem','hellgrauem','blauem'])
def test_existing_native_fill_colors_are_not_silently_claimed_as_fully_compiled(color):
    description=(f'Kreis mit grauem Rand und {color} Hintergrund. '
                 'Im Kreis eingeschrieben ist ein Dreieck ohne Füllung mit Spitze nach unten. '
                 'Die Spitzen des Dreiecks berühren den Kreisrand. '
                 'Die Form ist vertikal symmetrisch.')
    assert strict_declared_scene_program(description) is None


def test_actual_green_outline_catalog_entry_keeps_the_existing_native_route():
    from pathlib import Path
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    path=Path(__file__).resolve().parents[1]/'artifacts/descriptions/Finale_Wurzelformen_V3.xml'
    mapping=loadDescriptionMappingImpl(str(path),get_base_name_from_file_fn=getBaseNameFromFileImpl)
    assert strict_declared_scene_program(mapping['AC0304_2L_sia']) is None



def test_custom_numeric_object_id_does_not_get_mistaken_for_a_missing_declaration():
    claims,_=scoped_paint_claims('ein kreis ohne füllung.')
    program=dict(objects=[dict(id='circle_7',kind='circle')],relations=[],paint_claims=claims,
                 outline=False,no_gradient=True)
    root=ET.fromstring(program_svg(program,np.full((1,STRIDE),.5),100,100))
    assert root.find('{*}circle').get('fill')=='none'
    assert 6 not in active_fields(program,False)[0]
