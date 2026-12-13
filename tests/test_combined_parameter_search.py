"""Manual checks for coupled search and stable discrete variant coverage."""
import copy
from xml.etree import ElementTree as ET

import numpy as np

from src.imageConverterParameterSpace import combined_parameter, active_fields, local_schedule_key
from src.imageConverterSearchHistory import SearchHistory
from src.imageConverterDraftSearch import (
    typography_neighbor, restored_typography, transfer_object_proposal, native_combined, native_typography,
)
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg


def scene():
    return dict(objects=[dict(id='label',kind='text',label='Ab',font_family='Arial',font_weight=700)],
                relations=[],paint_claims=[],outline=False,no_gradient=False)


def test_pair_schedule_covers_every_free_pair_and_sign():
    program=scene(); base=np.full((1,STRIDE),.5); history=SearchHistory()
    fields=active_fields(program,True)[0]
    observed={}
    for cursor in range(4*len(fields)*(len(fields)-1)//2):
        candidate,operator=combined_parameter(program,base,cursor*2,True,history,viewport=(100,80))
        changed=tuple(f for f in fields if candidate[0,f]!=base[0,f])
        assert len(changed)==2 and operator=='coordinate_pair'
        observed.setdefault(changed,set()).add(tuple(np.sign(candidate[0,f]-base[0,f]) for f in changed))
    assert len(observed)==len(fields)*(len(fields)-1)//2
    assert all(signs=={(-1,-1),(-1,1),(1,-1),(1,1)} for signs in observed.values())


def test_learned_direction_improves_coupled_objective_and_ignores_fixed_fields():
    program=scene(); base=np.full((1,STRIDE),.5); history=SearchHistory()
    target=base.copy(); target[0,0]+=.02; target[0,1]-=.02
    def loss(row):
        return float(np.square(row-target).sum())
    for dx,dy in ((0,0),(.01,0),(-.01,0),(0,.01),(0,-.01),(.01,-.01)):
        row=base.copy(); row[0,0]+=dx; row[0,1]+=dy
        history.add(row,loss(row))
    candidate,operator=combined_parameter(program,base,1,False,history,viewport=(100,100))
    assert operator=='learned_direction'
    assert loss(candidate)<loss(base)
    assert candidate[0,0]>base[0,0] and candidate[0,1]<base[0,1]
    np.testing.assert_array_equal(candidate[0,4:6],base[0,4:6])
    assert np.max(np.abs(candidate-base))<=.005+1e-12


def test_flat_history_falls_back_to_signed_pair_without_invalid_values():
    program=scene(); base=np.full((1,STRIDE),.5); history=SearchHistory()
    for _ in range(4):
        history.add(base,1.)
    candidate,operator=combined_parameter(program,base,1,True,history,viewport=(100,100))
    assert operator=='coordinate_pair' and np.isfinite(candidate).all()


def test_discrete_plan_covers_each_label_even_when_incumbent_changes():
    program=scene(); second=copy.deepcopy(program['objects'][0]); second['id']='second'
    program['objects'].append(second); values=np.full((2,STRIDE),.5)
    visited={0:set(),1:set()}; original=copy.deepcopy(program)
    for turn in range(24):
        variant,proposal,index=typography_neighbor(program,values,turn)
        obj=variant['objects'][index]
        visited[index].add((obj['font_family'],obj['font_weight'],obj['text_decoration']))
        np.testing.assert_array_equal(proposal,values)
        assert local_schedule_key(program)==local_schedule_key(variant)
        program=variant  # Every trial winning must not reset or skew the plan.
    assert all(len(variants)==12 for variants in visited.values())
    assert original['objects'][0].get('text_decoration') is None


def test_typography_survives_export_archive_import_and_object_transfer():
    program=scene(); values=np.full((1,STRIDE),.5)
    program['objects'][0].update(font_family='Courier New',font_weight=400,text_decoration='underline')
    svg=program_svg(program,values.reshape(-1),100,100)
    text=next(node for node in ET.fromstring(svg).iter() if node.tag.endswith('}text'))
    assert text.get('text-decoration')=='underline'
    restored=restored_typography(scene(),svg)
    assert restored['objects']==program['objects']
    transferred,_,_=transfer_object_proposal((scene(),values),restored,values,0)
    assert transferred['objects']==program['objects']


def test_native_template_pair_preserves_zero_stroke_and_discrete_text():
    svg=('<svg xmlns="http://www.w3.org/2000/svg"><text id="label" x="20" y="30" '
         'stroke-width="0" font-family="Arial" font-weight="700">Ab</text></svg>')
    candidate,operator=native_combined(svg,[],[],0)
    node=next(node for node in ET.fromstring(candidate).iter() if node.tag.endswith('}text'))
    assert operator=='coordinate_pair'
    assert float(node.get('x'))==19.5 and float(node.get('y'))==29.5
    assert node.get('stroke-width')=='0'
    assert node.get('font-family')=='Arial' and node.get('font-weight')=='700'
    variants=set()
    for turn in range(12):
        variant=native_typography(svg,turn)
        text=next(node for node in ET.fromstring(variant).iter() if node.tag.endswith('}text'))
        variants.add((text.get('font-family'),text.get('font-weight'),text.get('text-decoration')))
        assert text.get('x')=='20' and text.get('y')=='30'
    assert len(variants)==12


def test_native_template_grayscale_pair_preserves_color():
    svg=('<svg xmlns="http://www.w3.org/2000/svg"><rect fill="#123456" '
         'x="20" y="30" width="20" height="10"/></svg>')
    candidate,operator=native_combined(svg,[],[],0,grayscale=True)
    node=next(node for node in ET.fromstring(candidate).iter() if node.tag.endswith('}rect'))
    assert operator=='coordinate_pair'
    assert float(node.get('x'))==19.5 and float(node.get('y'))==29.5
    assert node.get('fill')=='#123456'
    assert node.get('width')=='20' and node.get('height')=='10'


def test_native_template_learns_a_measured_direction():
    def svg(x,y):
        return f'<svg xmlns="http://www.w3.org/2000/svg"><rect x="{x}" y="{y}" width="20" height="10"/></svg>'
    points=[(20,30),(21,30),(19,30),(20,31),(20,29)]
    losses=[float((x-22)**2+(y-28)**2) for x,y in points]
    candidate,operator=native_combined(svg(20,30),[svg(x,y) for x,y in points],losses,1)
    node=next(node for node in ET.fromstring(candidate).iter() if node.tag.endswith('}rect'))
    assert operator=='learned_direction'
    assert float(node.get('x'))>20 and float(node.get('y'))<30


def test_angular_regression_uses_short_distance_across_zero():
    from src.imageConverterParameterSpace import combined_vector
    anchor=np.array([.999,.5]); scales=np.array([.002,.01])
    rows=[np.array([angle,.5]) for angle in (.995,.997,.001,.003)]
    # Loss decreases through the zero boundary towards .01 turns.
    losses=[float(((angle-.01+.5)%1.-.5)**2) for angle,_ in rows]
    candidate,operator=combined_vector(anchor,scales=scales,turn=1,rows=rows,losses=losses,cyclic=[0])
    assert operator=='learned_direction' and candidate[0]>anchor[0]
    assert candidate[1]==anchor[1]
