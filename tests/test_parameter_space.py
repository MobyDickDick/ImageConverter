"""Prepared parameter and retained-start checks; no conversion/benchmark run."""
import json
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterParameterSpace import (
    BroadParameters, ParameterVisits, active_fields, local_parameter, local_history, repair_parameters,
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
