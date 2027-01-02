"""Prepared regressions for parameter state, stale history and GUI fallback."""
import json
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from test_ac0301_search_path import DESCRIPTION, BAD, model
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg, sample_parameters
from src.imageConverterParameterSpace import repair_parameters
from src.iCCModules.imageCompositeConverterPrimitiveEvolution import validated_population_svg
from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity


def test_repaired_parameter_state_contains_the_paint_that_is_actually_drawn():
    program,values=model()
    ci=next(i for i,o in enumerate(program['objects']) if o['kind']=='circle')
    ti=next(i for i,o in enumerate(program['objects']) if o['kind']=='triangle')
    values[ci,9:12]=[.7,.1,.3]
    values[ti,9:12]=0.
    values[ti,15]=.8
    repaired=repair_parameters(program,values,100,100,False)
    assert np.allclose(repaired[ci,9:12],.7)
    assert np.allclose(repaired[ti,9:12],1.)
    assert repaired[ti,15]==0.
    rendered_svg=program_svg(program,repaired,100,100)
    imported=sample_parameters(program,rendered_svg,100,100,project=True).reshape(-1,STRIDE)
    # SVG formatting quantizes colors; state and observation agree to 8-bit precision.
    assert np.allclose(repaired[:,9:12],imported[:,9:12],atol=1/255)


def test_saved_population_identity_must_match_the_current_constructor():
    program,values=model()
    assertions=description_assertions(DESCRIPTION)
    original=validated_population_svg(program,values,100,100,(255,255,255),assertions)
    saved=candidate_identity(original)
    ci=next(i for i,o in enumerate(program['objects']) if o['kind']=='circle')
    values[ci,5]=.8
    with pytest.raises(ValueError,match='historical_candidate_changed'):
        validated_population_svg(program,values,100,100,(255,255,255),assertions,expected_identity=saved)


@pytest.mark.parametrize('opacity,width', [('0.01','2'),('1','0.001')])
def test_named_white_outline_cannot_be_made_effectively_invisible(opacity,width):
    program,values=model()
    root=ET.fromstring(program_svg(program,values,100,100))
    triangle=root.find('{*}polygon')
    triangle.set('stroke-opacity',opacity)
    triangle.set('stroke-width',width)
    with pytest.raises(ValueError):
        validate_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(DESCRIPTION))


@pytest.mark.parametrize('collector',['sample','geometric'])
def test_gui_keeps_active_template_floor_when_its_description_is_open(tmp_path,monkeypatch,collector):
    from src import imageConverterGui as gui
    from src import imageConverterTemplateTopology as topology
    program,values=model()
    valid=program_svg(program,values,100,100)
    validate_svg_assertions(valid,description_assertions(DESCRIPTION))
    (tmp_path/'sample.svg').write_text(BAD,encoding='utf-8')
    job=dict(width=100,height=100,description=DESCRIPTION,sample='previous.svg',sample_explicit=True,
             result=False,conversion_policy='description_guided_v1')
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    quality=dict(passed=False,observed_foreground_pixels=100,output_foreground_pixels=100,
                 normalized_mse=.1,foreground_mse=.1,foreground_iou=.8,edge_alignment=.8)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *args:dict(quality))
    checks = []
    class ActiveReferenceFloor:
        def __init__(self,original,width,height):
            assert '50,60 45,45 55,45' in original
            assert (width,height)==(100,100)
        def error(self,changed):
            checks.append(changed)
            return 'changed_active_template'
    monkeypatch.setattr(topology,'TemplateTopology',ActiveReferenceFloor)
    if collector=='sample':
        output=tmp_path/'output/refined.svg'
        output.parent.mkdir()
        output.write_text(valid,encoding='utf-8')
        output.with_suffix('.json').write_text(json.dumps(dict(result=True,passed=False,improved=True)),encoding='utf-8')
        gui.collect_sample_result(tmp_path,job,0)
        # The delivered copy gains canvas containment and XML formatting;
        # its primitive geometry and paint must still match the active sample.
        retained=ET.parse(output).getroot()
        original=ET.fromstring(BAD)
        assert [(n.tag,n.attrib) for n in retained]==[(n.tag,n.attrib) for n in original]
        assert job['sample_report']['rejected_template_topology']=='changed_active_template'
        assert not job['sample_report']['passed']
    else:
        (tmp_path/'geometric-draft.svg').write_text(valid,encoding='utf-8')
        gui.collect_geometric_draft(tmp_path,job)
        assert job['rejected_template_topology']=='changed_active_template'
    assert checks and job.get('quality')!='passed'
    assert not (tmp_path/'result.svg').exists()
    assert (tmp_path/'sample.svg').read_text(encoding='utf-8')==BAD



def test_fresh_cli_and_gui_choose_the_same_complete_declared_contract():
    from src.iCCModules.imageCompositeConverterSceneConstraints import strict_declared_scene_program, continuous_program
    from src.imageConverterDraftSearch import declared_program
    expected=declared_program(DESCRIPTION)
    assert strict_declared_scene_program(DESCRIPTION)==expected
    assert continuous_program(DESCRIPTION)==expected
    unresolved=DESCRIPTION+' Zwei Linien berühren etwas.'
    assert strict_declared_scene_program(unresolved) is None



def test_complete_contract_prevents_a_semantic_badge_detour():
    import inspect
    from src.iCCModules.imageCompositeConverterIterationDispatch import runPreparedIterationModeImpl
    marker=object()
    args={name:None for name in inspect.signature(runPreparedIterationModeImpl).parameters}
    args.update(mode='semantic_badge',description=DESCRIPTION,params={},
                run_non_composite_iteration_fn=lambda **kwargs:marker,
                run_semantic_badge_iteration_fn=lambda **kwargs:pytest.fail('semantic detour'))
    assert runPreparedIterationModeImpl(**args) is marker
