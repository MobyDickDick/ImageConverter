"""Prepared partial-ID/mixed-kind regressions; no renderer or conversion worker."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters


def program(objects,relations=()):
    return dict(objects=objects,relations=list(relations),paint_claims=[],outline=False,no_gradient=True)


@pytest.mark.parametrize('project',[False,True])
def test_anonymous_circle_cannot_consume_a_later_unique_identity(project):
    model=program([dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle')])
    svg=('<svg width="100" height="100">'
         '<circle id="circle_1" cx="70" cy="30" r="9" fill="red"/>'
         '<circle cx="20" cy="60" r="4" fill="blue"/></svg>')
    values=sample_parameters(model,svg,100,100,project=project)
    assert values is not None
    rows=values.reshape(2,STRIDE)
    assert np.allclose(rows[:,:2],[[.2,.6],[.7,.3]])
    assert np.allclose(rows[:,6:9],[[0.,0.,1.],[1.,0.,0.]])


@pytest.mark.parametrize('project',[False,True])
def test_mixed_kinds_keep_unique_anchors_without_trusting_wrong_kind_ids(project):
    model=program([dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle'),
                   dict(id='rect_0',kind='rect'),dict(id='ellipse_0',kind='ellipse')])
    svg=('<svg width="100" height="100">'
         '<circle id="circle_1" cx="70" cy="30" r="9" fill="red"/>'
         '<rect id="circle_0" x="10" y="80" width="20" height="10" fill="green"/>'
         '<circle cx="20" cy="20" r="4" fill="blue"/>'
         '<ellipse id="ellipse_0" cx="60" cy="70" rx="8" ry="4" fill="yellow"/></svg>')
    values=sample_parameters(model,svg,100,100,project=project)
    assert values is not None
    rows=values.reshape(4,STRIDE)
    assert np.allclose(rows[:,:4],[[.2,.2,.08,.08],[.7,.3,.18,.18],
                                 [.2,.85,.2,.1],[.6,.7,.16,.08]])
    assert np.allclose(rows[0,6:9],[0.,0.,1.])
    assert np.allclose(rows[1,6:9],[1.,0.,0.])


def test_text_content_wins_over_a_misleading_unique_id(monkeypatch):
    from src.iCCModules import imageCompositeConverterTextGeometry as fonts
    monkeypatch.setattr(fonts,'native_font',lambda *args:SimpleNamespace(text_length=lambda value,fontsize:5.))
    model=program([dict(id='text_0',kind='text',label='A'),dict(id='text_1',kind='text',label='B')])
    svg=('<svg width="100" height="100">'
         '<text id="text_0" x="20" y="40" font-size="10">B</text>'
         '<text id="text_1" x="70" y="40" font-size="10">A</text></svg>')
    values=sample_parameters(model,svg,100,100,project=True)
    assert values is not None
    assert np.allclose(values.reshape(2,STRIDE)[:,0],[.725,.225])


def test_empty_new_plan_is_valid_and_does_not_start_test_workers(tmp_path,monkeypatch,capsys):
    from tools import manual_test_runner as runner
    path=tmp_path/'plan.json'
    path.write_text(json.dumps(dict(new=[],exclude_files=[],exclude_nodes=[])),encoding='utf-8')
    plan=runner.load_plan(path)
    monkeypatch.setattr(runner,'OUTPUT',tmp_path/'reports')
    monkeypatch.setattr(runner,'fingerprint',lambda:'unchanged')
    monkeypatch.setattr(runner,'run_file',lambda *args,**kwargs:pytest.fail('test worker started for empty new stage'))
    assert runner.run_stage('new',plan)==0
    report=json.loads((runner.OUTPUT/'latest-new.json').read_text(encoding='utf-8'))
    assert report['results']==[] and report['counts']=={}
    assert runner.green_gate(report,'unchanged')
    assert 'Keine neuen Testfälle' in capsys.readouterr().out


def test_gui_launcher_does_not_schedule_background_tests_by_default(monkeypatch):
    from tools import start_web_server as launcher
    monkeypatch.delenv('IMAGE_CONVERTER_BACKGROUND_TESTS',raising=False)
    fake=SimpleNamespace(stdout=['ImageConverter: http://localhost:8000\n'],wait=lambda:0)
    monkeypatch.setattr(launcher.subprocess,'Popen',lambda *args,**kwargs:fake)
    monkeypatch.setattr(launcher.threading,'Thread',lambda *args,**kwargs:pytest.fail('automatic test thread created'))
    assert launcher.main([])==0



def test_an_unnamed_parent_is_bound_before_diagonal_geometry_beats_a_wrong_line_id():
    model=program([dict(id='line_0',kind='line'),
                   dict(id='diagonal_0',kind='line',role='diagonal'),
                   dict(id='square_0',kind='square')],
                  [dict(kind='diagonal',objects=['square_0','diagonal_0'],corners=[0,2])])
    svg=('<svg width="100" height="100">'
         '<line id="diagonal_0" x1="5" y1="5" x2="10" y2="5" stroke="gray"/>'
         '<rect x="20" y="20" width="40" height="40" fill="none" stroke="gray"/>'
         '<line x1="20" y1="20" x2="60" y2="60" stroke="gray"/></svg>')
    values=sample_parameters(model,svg,100,100,project=True)
    assert values is not None
    rows=values.reshape(3,STRIDE)
    # Inspect raw imported rows: geometry() would snap a wrongly imported
    # diagonal onto its parent and could hide the bad assignment.
    assert np.allclose(rows[0,:3],[.075,.05,.05])
    assert np.allclose(rows[1,:3],[.4,.4,np.sqrt(3200)/100])
    assert np.isclose(rows[1,4],.125)
    assert np.allclose(rows[2,:4],[.4,.4,.4,.4])
