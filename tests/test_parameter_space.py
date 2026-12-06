"""Prepared parameter and retained-start checks; no conversion/benchmark run."""
import json
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterParameterSpace import (
    BroadParameters, ParameterVisits, active_fields, anchored_resize, local_parameter, local_history, local_schedule_key, repair_parameters,
)
from src.imageConverterSearchHistory import SearchHistory
from src.imageConverterDraft import saved_start_paths
from src.imageConverterDraftSearch import declared_program
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,program_svg,sample_parameters,geometry


def plain(kind):
    return dict(objects=[dict(id='object_0',kind=kind)],relations=[],paint_claims=[],outline=False,no_gradient=False)


def test_wrap_and_large_diagonal_lengths_survive_parameter_repair():
    p=np.full((1,STRIDE),.5); p[0,4]=-.02; p[0,16]=1.03; p[0,2]=1.3
    repaired=repair_parameters(plain('line'),p,100,100,False)
    assert repaired[0,4]==pytest.approx(.98)
    assert repaired[0,16]==pytest.approx(.03)
    assert repaired[0,2]==1.3


def test_square_width_mutation_does_not_shrink_against_stale_height():
    p=np.full((1,STRIDE),.5); p[0,2:4]=[.8,.1]
    repaired=repair_parameters(plain('square'),p,100,200,False)
    np.testing.assert_allclose(repaired[0,2:4],[.8,.4])


def test_measured_incumbent_gets_refinement_even_among_many_other_layouts():
    base=np.full((1,STRIDE),.5); histories={}
    programs=[]
    for index in range(40):
        program=plain('rect'); program['layout']=index
        history=SearchHistory(); history.add(base,1+index)
        histories[json.dumps(program,sort_keys=True)]=(program,history)
        programs.append(program)
    winner=programs[-1]
    for turn in (0,1,2,4,5,6):
        program,history,focused=local_history(histories,(winner,base),turn,np.random.default_rng(17))
        assert program==winner and focused
        np.testing.assert_array_equal(history.best,base)


def test_derived_diagonal_geometry_does_not_consume_independent_search_coordinates():
    program=declared_program('Ein Quadrat mit beiden Diagonalen.')
    for obj,fields in zip(program['objects'],active_fields(program,False)):
        if obj.get('owner'):
            assert not set(fields)&{0,1,2,3,4}
            assert {5,9,10,11}<=set(fields)


def test_stratified_starts_reach_all_position_bands_and_all_fill_modes():
    program=plain('rect'); rng=np.random.default_rng(17)
    explorer=BroadParameters(rng); base=np.full((1,STRIDE),.5)
    samples=np.array([explorer.proposal(program,base,False)[0] for _ in range(16)])
    for field in (0,1,4,6,7,8,16):
        assert set((samples[:,field]*16).astype(int))==set(range(16))
    assert set(samples[:,15])=={0.,.5,1.}
    assert samples[:,0].min()<.08 and samples[:,0].max()>.92
    assert samples[:,2].max()>.7 and samples[:,2].min()<.065


def test_local_steps_visit_discrete_angles_and_fill_modes():
    program=plain('square'); program['symmetry_axes']=[dict(direction='horizontal')]
    base=np.full((1,STRIDE),.5); base[0,4]=0
    history=SearchHistory(); history.add(base,1.)
    rng=np.random.default_rng(4)
    angle_moves=[]; fill_moves=[]; visited=set(); amounts=set()
    for turn in range(2*sum(map(len,active_fields(program,True)))):
        candidate,i,field=local_parameter(program,base,turn,True,history,rng)
        visited.add(field)
        if field==4:
            angle_moves.append(candidate[i,field])
        elif field==15:
            fill_moves.append(candidate[i,field])
        else:
            amounts.add(round(abs(candidate[i,field]-base[i,field]),6))
    assert set(angle_moves)=={-.125,.125}
    assert set(fill_moves)=={0.,1.}
    assert set(active_fields(program,True)[0])==visited
    assert min(amounts)<.001 and max(amounts)>=.015


@pytest.mark.parametrize('viewport',[(64,64),(320,180)])
def test_first_pixel_sweep_can_correct_pose_size_stroke_and_paint_together(viewport):
    from types import SimpleNamespace
    width,height=viewport
    program=plain('rect')
    base=np.full((1,STRIDE),.5)
    base[0,2:6]=[.2,.2,0.,.1]
    base[0,16]=.25
    target=base.copy()
    target[0,:4]+=[.5/width,-.5/height,1/width,1/height]
    target[0,5]+=.5/(.1*min(width,height))
    target[0,6:12]+=2/255.
    def loss(values):
        return float(np.square(values-target).sum())
    history=SimpleNamespace(proposal=lambda *args,**kwargs:
                            pytest.fail('finite differences must keep their measured anchor'))
    initial=loss(base)
    for turn in range(2*sum(map(len,active_fields(program,True)))):
        candidate,_,_=local_parameter(program,base,turn,True,history,np.random.default_rng(17),viewport=viewport)
        if loss(candidate)<loss(base):
            base=candidate
    assert initial>0 and loss(base)<1e-24


def test_font_changes_preserve_coordinate_schedule_but_new_geometry_does_not():
    import copy
    program=dict(objects=[dict(id='text_0',kind='text',label='A',font_family='Arial',font_weight=700)],relations=[])
    changed=copy.deepcopy(program)
    changed['objects'][0].update(font_family='Courier New',font_weight=400)
    assert local_schedule_key(program)==local_schedule_key(changed)
    changed['objects'][0]['label']='B'
    assert local_schedule_key(program)!=local_schedule_key(changed)


@pytest.mark.parametrize('viewport',[(64,64),(512,160)])
def test_local_refinement_reaches_subpixel_pose_and_size_without_coarsening_again(viewport):
    from types import SimpleNamespace
    width,height=viewport
    program=plain('rect')
    values=np.full((1,STRIDE),.5)
    values[0,2:6]=[.2,.2,0.,.1]
    target=values.copy()
    target[0,:4]+=[.9375/width,-.9375/height,1.875/width,1.875/height]
    target[0,5]+=.9375/(.1*min(width,height))
    def loss(candidate):
        return float(np.square(candidate-target).sum())
    history=SimpleNamespace(proposal=lambda *a,**k:pytest.fail('unmeasured anchor'))
    previous=loss(values)
    for turn in range(8*sum(map(len,active_fields(program,True)))):
        candidate,_,_=local_parameter(program,values,turn,True,history,np.random.default_rng(17),viewport=viewport)
        if loss(candidate)<previous:
            values,previous=candidate,loss(candidate)
    assert previous<1e-24


@pytest.mark.parametrize('kind',['rect','ellipse','rhombus','triangle','line','square','circle'])
@pytest.mark.parametrize('angle',[0.,.117])
def test_coupled_resize_retains_the_opposite_extent_and_unrelated_paint(kind,angle):
    width,height=180,110
    program=plain(kind)
    program['objects'].append(dict(id='label_0',kind='text',label='V'))
    base=np.full((2,STRIDE),.5)
    base[0,:6]=[.5,.5,.3,.2,angle,.15]
    base=repair_parameters(program,base,width,height,True)
    original=geometry(program,base,width,height)['object_0']
    axes=[0] if kind=='line' else [0,1]
    actions=[]
    for turn in range(4*len(axes)):
        values,index,action=anchored_resize(program,base,turn,True,viewport=(width,height))
        assert index==0
        after=geometry(program,repair_parameters(program,values,width,height,True),width,height)['object_0']
        radians=0. if kind=='circle' else angle*2*np.pi
        unit=np.array([np.cos(radians),np.sin(radians)])
        if action['axis']==1:
            unit=np.array([-unit[1],unit[0]])
        axis,fixed=action['axis'],action['fixed_side']
        expected=original['center']+fixed*original['size'][axis]/2*unit
        actual=after['center']+fixed*after['size'][axis]/2*unit
        np.testing.assert_allclose(actual,expected,atol=1e-10)
        np.testing.assert_allclose(after['size'][axis]-original['size'][axis],action['pixels'],atol=1e-10)
        np.testing.assert_array_equal(values[1],base[1])
        np.testing.assert_array_equal(values[0,4:],base[0,4:])
        if kind in {'square','circle'}:
            assert after['size'][0]==pytest.approx(after['size'][1])
        actions.append((axis,fixed,np.sign(action['pixels'])))
    assert set(actions)=={(axis,fixed,sign) for axis in axes for fixed in (-1,1) for sign in (-1,1)}


@pytest.mark.parametrize('axis',[0,1])
@pytest.mark.parametrize('angle',[0.,.119])
def test_coupled_resize_can_correct_an_edge_that_single_coordinate_steps_cannot(axis,angle):
    width,height=180,110
    program=plain('rect')
    base=np.full((1,STRIDE),.5)
    base[0,:6]=[.5,.5,.4,.3,angle,.15]
    unit=np.array([np.cos(angle*2*np.pi),np.sin(angle*2*np.pi)])
    if axis==1:
        unit=np.array([-unit[1],unit[0]])
    def bounds(values):
        shape=geometry(program,values,width,height)['object_0']
        centre=shape['center']@unit
        return np.array([centre-shape['size'][axis]/2,centre+shape['size'][axis]/2])
    target=bounds(base)+[1.5,0.]
    def loss(values):
        return float(abs(bounds(values)-target)@[1.,10.])
    initial=loss(base)
    for sign in (-1,1):
        shifted=base.copy()
        shifted[0,:2]+=sign*.25*unit/[width,height]
        resized=base.copy()
        resized[0,2+axis]+=sign*.5/(width if axis==0 else height)
        assert loss(shifted)>initial and loss(resized)>initial
    turn=None
    for proposal_turn in range(8):
        _,_,action=anchored_resize(program,base,proposal_turn,True,viewport=(width,height))
        if action['axis']==axis and action['fixed_side']==1 and action['pixels']<0:
            turn=proposal_turn
            break
    assert turn is not None
    for _ in range(3):
        candidate,_,_=anchored_resize(program,base,turn,True,viewport=(width,height))
        assert loss(candidate)<loss(base)
        base=candidate
    assert loss(base)<1e-10


@pytest.mark.parametrize('kind',['rect','ellipse','rhombus','triangle','square','circle'])
def test_outline_width_can_change_without_moving_the_outer_extents(kind):
    width,height=180,110
    program=plain(kind)
    base=np.full((1,STRIDE),.5)
    base[0,:6]=[.5,.5,.3,.2,.117,.2]
    base=repair_parameters(program,base,width,height,True)
    before=geometry(program,base,width,height)['object_0']
    for turn in (8,9):
        values,index,action=anchored_resize(program,base,turn,True,viewport=(width,height))
        assert index==0 and action['mode']=='outer_outline'
        after=geometry(program,repair_parameters(program,values,width,height,True),width,height)['object_0']
        np.testing.assert_allclose(after['center'],before['center'])
        np.testing.assert_allclose(np.array(after['size'])+after['stroke'],np.array(before['size'])+before['stroke'])
        assert after['stroke']-before['stroke']==pytest.approx(action['pixels'])
        np.testing.assert_array_equal(values[0,6:],base[0,6:])


def test_coupled_resize_never_mutates_a_derived_diagonal_independently():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
    text='Ein Quadrat mit beiden Diagonalen und einer Linie.'
    program=declared_program(text)
    values=np.full((len(program['objects']),STRIDE),.4)
    values=repair_parameters(program,values,140,180,True)
    for turn in range(16):
        candidate,index,_=anchored_resize(program,values,turn,True,viewport=(140,180))
        assert not program['objects'][index].get('owner')
        assert program['objects'][index].get('role')!='diagonal'
        repaired=repair_parameters(program,candidate,140,180,True)
        validate_svg_assertions(program_svg(program,repaired,140,180),description_assertions(text))


def test_visited_ranges_are_serializable_marginal_observations():
    stats=ParameterVisits(); program=plain('rect'); base=np.full((1,STRIDE),.5)
    stats.add(program,base,True); base[0,0]=.95; stats.add(program,base,True)
    report=stats.report(); json.dumps(report,allow_nan=False)
    assert report['object_0']['x']==dict(samples=2,minimum=.5,maximum=.95,marginal_bins=2)


@pytest.mark.parametrize('text',[
    'Ein Quadrat mit beiden Diagonalen und einer Linie.',
    'Ein Rechteck und eine Ellipse.',
])
def test_retained_native_scenes_import_back_into_search_parameters(text):
    program=declared_program(text)
    values=np.full((len(program['objects']),STRIDE),.4)
    for i,obj in enumerate(program['objects']):
        values[i,:6]=[.2+.15*i,.4,.2,.12,.04*i,.2]
    svg=program_svg(program,values,160,120)
    imported=sample_parameters(program,svg,160,120)
    assert imported is not None
    expected=geometry(program,values,160,120); actual=geometry(program,imported,160,120)
    for key in expected:
        np.testing.assert_allclose(actual[key]['points'],expected[key]['points'],atol=1e-4)


def test_ranked_saved_start_is_first_and_an_escaping_manifest_path_is_ignored(tmp_path):
    for name in ('aaa.svg','zzz.svg'):
        (tmp_path/name).write_text('<svg/>')
    (tmp_path/'manifest.json').write_text(json.dumps(dict(candidates=[
        dict(file='aaa.svg',rank=[True,True,10]),dict(file='zzz.svg',rank=[False,False,.1]),
        dict(file='../outside.svg',rank=[False,False,0]) ])))
    starts=saved_start_paths(tmp_path)
    assert [p.name for p in starts]==['zzz.svg','aaa.svg']


def test_retained_diagonals_are_rebound_by_corners_when_svg_line_order_changes():
    program=declared_program('Ein Quadrat mit beiden Diagonalen und einer Linie.')
    values=np.full((len(program['objects']),STRIDE),.4)
    for obj,row in zip(program['objects'],values):
        if obj['id']=='line_0':
            row[:6]=[.1,.2,.08,.04,0,.2]
    root=ET.fromstring(program_svg(program,values,160,120))
    lines=[node for node in root if node.tag.endswith('line')]
    for node in lines:
        root.remove(node); node.attrib.pop('id',None)
    root.extend(reversed(lines))
    imported=sample_parameters(program,ET.tostring(root,encoding='unicode'),160,120)
    assert imported is not None
    expected=geometry(program,values,160,120); actual=geometry(program,imported,160,120)
    for key in expected:
        np.testing.assert_allclose(actual[key]['points'],expected[key]['points'],atol=1e-4)
