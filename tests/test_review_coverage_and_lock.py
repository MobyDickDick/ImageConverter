"""Prepared dispatch/import/lock-message checks; no renderer or test worker."""
import inspect
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,program_svg,sample_parameters
from src.iCCModules.imageCompositeConverterScopedPaint import scoped_paint_claims


def test_reimport_after_drawing_order_change_preserves_two_distinct_circle_identities():
    claims,_=scoped_paint_claims('ein kreis ohne füllung und ein gefüllter kreis.')
    program=dict(objects=[dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle')],
                 relations=[],paint_claims=claims,outline=False,no_gradient=True)
    values=np.full((2,STRIDE),.5)
    values[:,0]=[.25,.75]
    values[:,2:4]=.25
    root=ET.fromstring(program_svg(program,values,100,100))
    circles=root.findall('{*}circle')
    root.remove(circles[0]);root.append(circles[0])
    imported=sample_parameters(program,ET.tostring(root,encoding='unicode'),100,100,project=True)
    assert imported is not None
    imported=imported.reshape(2,STRIDE)
    assert np.allclose(imported[:,0],[.25,.75])
    assert imported[0,15]==0. and imported[1,15]>.15


def test_actual_runtime_keeps_green_outline_native_model_selection(monkeypatch):
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules import imageCompositeConverterPrimitiveEvolution as population
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    from src.iCCModules import imageCompositeConverterSceneInitialization as starts
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    from src.iCCModules import imageCompositeConverterModelSelection as selection
    monkeypatch.setattr(portfolio,'settings',lambda:None)
    monkeypatch.setattr(adaptive,'current_search',lambda:None)
    monkeypatch.setattr(selection,'current_search',lambda:None)
    monkeypatch.setattr(starts,'observed_scene_parameters',lambda *args,**kwargs:pytest.fail('unexpected raster initialization'))
    monkeypatch.setattr(starts,'observed_scene_proposals',lambda *args,**kwargs:pytest.fail('unexpected raster hypotheses'))
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    catalog=Path(__file__).resolve().parents[1]/'artifacts/descriptions/Finale_Wurzelformen_V3.xml'
    mapping=loadDescriptionMappingImpl(str(catalog),get_base_name_from_file_fn=getBaseNameFromFileImpl)
    class ReachedExpectedNativeSelection(Exception):
        pass
    def select(self,proposals):
        name,fit,supported=next(iter(proposals))
        assert name=='description_circle_triangle_outline'
        raise ReachedExpectedNativeSelection()
    monkeypatch.setattr(ModelSelection,'run',select)
    monkeypatch.setattr(population,'evolve_primitives',lambda *args,**kwargs:pytest.fail('unexpected population search'))
    args={name:None for name in inspect.signature(runtime.runNonCompositeIterationImpl).parameters}
    args.update(mode='non_composite',params={},width=80,height=80,base_name='anonymous',
                description=mapping['AC0304_2L_sia'],perc_img=np.zeros((80,80,3),dtype=np.uint8),
                print_fn=lambda *args:None,write_validation_log_fn=lambda *args:None,
                render_svg_to_numpy_fn=lambda *args:pytest.fail('real renderer reached'),
                calculate_error_fn=lambda *args:pytest.fail('pixel comparison reached'))
    with pytest.raises(ReachedExpectedNativeSelection):
        runtime.runNonCompositeIterationImpl(**args)


@pytest.mark.parametrize('stage',['new','rest'])
def test_busy_teststarter_reports_running_stage_without_starting_a_worker(stage,tmp_path,monkeypatch,capsys):
    from tools import manual_test_runner as runner,start_web_server
    monkeypatch.setattr(runner,'OUTPUT',tmp_path)
    monkeypatch.setattr(runner,'load_plan',lambda:{})
    monkeypatch.setattr(start_web_server,'acquire_lock',lambda path:None)
    monkeypatch.setattr(runner,'run_stage',lambda *args,**kwargs:pytest.fail('parallel worker started'))
    folder=str(tmp_path/'old-rest')
    (tmp_path/'latest-rest.json').write_text(json.dumps(dict(status='running',folder=folder)),encoding='utf-8')
    assert runner.main([stage])==2
    output=capsys.readouterr().out
    assert 'Gemeldete aktive Stufe: rest' in output and folder in output
    assert 'nicht löschen' in output
