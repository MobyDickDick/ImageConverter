"""Prepared isolation checks; no deliberately stuck worker probes."""
import base64
import io
import time
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src import imageConverterNativeEvaluation as evaluation
from src import imageConverterNativeRefinement as refinement


def test_late_completed_reply_is_discarded_and_its_process_tree_closed(monkeypatch):
    clock = SimpleNamespace(now=0.)
    events = []
    process = SimpleNamespace(stdin=io.StringIO(),stdout=io.StringIO(),wait=lambda:events.append('reaped'))
    worker = evaluation.EvaluationWorker(dict(marker='reference'))
    class ImmediateThread:
        def __init__(self,*,target,args=(),**kwargs):
            self.target,self.args = target,args
        def start(self):
            self.target(*self.args)
    def start():
        worker.process = process
        worker.close_job = lambda:events.append('tree_closed')
    def exchange(proc,request,responses):
        assert request['context']==dict(marker='reference')
        clock.now = 1.1
        responses.put(dict(id=request['id'],status='ok',svg='<svg id="late"/>'))
    monkeypatch.setattr(evaluation,'time',SimpleNamespace(monotonic=lambda:clock.now))
    monkeypatch.setattr(evaluation,'threading',SimpleNamespace(Thread=ImmediateThread))
    monkeypatch.setattr(worker,'_start',start)
    monkeypatch.setattr(evaluation,'_exchange',exchange)
    assert worker.evaluate('<svg/>',deadline=1.)==dict(status='deadline')
    assert events==['tree_closed','reaped'] and worker.process is None


def test_bounded_evaluations_continue_with_other_regions_and_retain_normalized_frontier(monkeypatch):
    clock = SimpleNamespace(now=0.)
    calls = []
    monkeypatch.setattr(refinement,'time',SimpleNamespace(monotonic=lambda:clock.now))
    def actions(svg,*args):
        root = ET.fromstring(svg)
        assert root.get('forbidden') is None
        items = []
        for family in ('gradient','frame','band'):
            name = 'gradient_offset' if family=='gradient' else family+'_width'
            def edit(delta,family=family):
                root.set('family',family)
            items.append((name,edit))
        return root,items
    monkeypatch.setattr(refinement,'_actions',actions)
    def consider(svg,*,deadline):
        root = ET.fromstring(svg)
        family = root.get('family')
        assert 0<deadline-clock.now<=2.+1e-9
        assert deadline<=9.
        calls.append(family)
        if len(calls)==1:
            # Returned status only: no actual wait or worker hang is used.
            clock.now = deadline
            return dict(status='deadline',loss=-1000.,svg='<svg forbidden="1"/>')
        if len(calls)>2:
            assert root.get('normalized')=='1'
        clock.now += .1
        root.set('normalized','1')
        return dict(status='ok',loss=100-len(calls),svg=ET.tostring(root,encoding='unicode'))
    report = refinement.fit_native_template('<svg/>',40,80,consider,deadline=9.,
        session=SimpleNamespace(reason=lambda:None),initial_loss=100.,bounded_evaluations=True)
    assert calls[:3]==['gradient','frame','band']
    assert report['families']['gradient']['timeouts']==1
    assert report['families']['frame']['proposals']>0
    assert report['families']['band']['proposals']>0
    assert report['accepted']==len(calls)-1


def test_normal_isolated_evaluation_matches_sample_renderer_and_closes_cleanly():
    # A normal successful round trip, not a synthetic hang/crash experiment.
    from src.imageConverterSample import render_svg
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">'
           '<rect x="5" y="5" width="30" height="70" fill="silver" stroke="gray"/></svg>')
    target = render_svg(svg,40,80)
    worker = evaluation.EvaluationWorker(dict(width=40,height=80,description='Ein Rechteck.',
        baseline=svg,target=base64.b64encode(target.tobytes()).decode('ascii')))
    try:
        initialized = worker.prepare(deadline=time.monotonic()+60.)
        assert initialized['status']=='ready' and initialized['started']
        assert worker.prepare(deadline=time.monotonic()+1.)==dict(status='ready',started=False)
        result = worker.evaluate(svg,deadline=time.monotonic()+2.)
        assert result['status']=='ok'
        pixels = np.frombuffer(base64.b64decode(result['pixels']),dtype=np.uint8).reshape(80,40,3)
        assert np.array_equal(pixels,target)
        assert result['loss']==pytest.approx(0.,abs=1e-10)
        assert result['quality']['passed']
    finally:
        worker.close()
    assert worker.process is None and worker.close_job is None


def test_preparation_handshake_is_reused_without_resending_reference(monkeypatch):
    requests = []
    clock = SimpleNamespace(now=0.)
    worker = evaluation.EvaluationWorker(dict(reference='current image'))
    class ImmediateThread:
        def __init__(self,*,target,args,**kwargs):
            self.target,self.args = target,args
        def start(self):
            self.target(*self.args)
    process = SimpleNamespace(poll=lambda:None)
    def start():
        worker.process = process
    def exchange(proc,request,responses):
        requests.append(dict(request))
        if request.get('op')=='prepare':
            clock.now += 3.
            responses.put(dict(id=request['id'],status='ready',context_ready=True))
        else:
            responses.put(dict(id=request['id'],status='ok',context_ready=True))
    monkeypatch.setattr(evaluation,'threading',SimpleNamespace(Thread=ImmediateThread))
    monkeypatch.setattr(evaluation,'time',SimpleNamespace(monotonic=lambda:clock.now))
    monkeypatch.setattr(evaluation,'_exchange',exchange)
    monkeypatch.setattr(worker,'_start',start)
    first = worker.prepare(deadline=10.)
    assert first['status']=='ready' and first['started']
    assert worker.prepare(deadline=10.)==dict(status='ready',started=False)
    assert worker.evaluate('<svg/>',deadline=5.)['status']=='ok'
    assert requests==[dict(op='prepare',id=1,context=dict(reference='current image')),
                      dict(svg='<svg/>',id=2)]


@pytest.mark.parametrize('phase_seconds,startup_allowance',[(18.,9.),(30.,10.)])
def test_cold_start_longer_than_two_seconds_does_not_consume_family_allowances(
        monkeypatch,phase_seconds,startup_allowance):
    clock = SimpleNamespace(now=0.,ready=False)
    calls = []
    monkeypatch.setattr(refinement,'time',SimpleNamespace(monotonic=lambda:clock.now))
    def actions(svg,*args):
        root = ET.fromstring(svg)
        items = []
        for family in ('gradient','frame','band'):
            def edit(delta,family=family):
                root.set('family',family)
            items.append(('gradient_offset' if family=='gradient' else family+'_width',edit))
        return root,items
    def prepare(*,deadline):
        if clock.ready:
            return dict(status='ready',started=False)
        assert deadline==startup_allowance
        clock.now += 3.  # Ordinary initialization cost; no sleep/process/render.
        clock.ready = True
        return dict(status='ready',started=True)
    def consider(svg,*,deadline):
        assert clock.ready
        assert deadline-clock.now==pytest.approx(2.)
        calls.append((ET.fromstring(svg).get('family'),clock.now))
        clock.now += .1
        return 100-len(calls)
    monkeypatch.setattr(refinement,'_actions',actions)
    report = refinement.fit_native_template('<svg/>',40,80,consider,deadline=phase_seconds,
        session=SimpleNamespace(reason=lambda:None),initial_loss=100.,bounded_evaluations=True,
        prepare_evaluation=prepare)
    assert [family for family,_ in calls[:3]]==['gradient','frame','band']
    assert calls[0][1]==pytest.approx(3.)
    assert report['startup']['starts']==1 and report['startup']['status']=='ready'
    assert report['startup']['elapsed_seconds']==pytest.approx(3.)
    assert report['startup']['allocated_seconds']==startup_allowance
    assert report['startup']['released_seconds']==pytest.approx(startup_allowance-3.)
    for stats in report['families'].values():
        assert stats['allocated_seconds']==pytest.approx((phase_seconds-3.)/3)
        assert stats['elapsed_seconds']==pytest.approx(.8)
        assert stats['proposals']==8 and stats['timeouts']==0


@pytest.mark.parametrize('recovery_seconds',[0.,2.])
def test_unused_startup_reserve_funds_more_region_proposals_without_double_credit(monkeypatch,recovery_seconds):
    clock = SimpleNamespace(now=0.,initialized=False,recovered=False)
    calls = []
    monkeypatch.setattr(refinement,'time',SimpleNamespace(monotonic=lambda:clock.now))
    def actions(svg,*args):
        root = ET.fromstring(svg)
        items = []
        for family in ('gradient','frame','band'):
            def edit(delta,family=family):
                root.set('family',family)
            items.append(('gradient_offset' if family=='gradient' else family+'_width',edit))
        return root,items
    def prepare(*,deadline):
        if not clock.initialized:
            assert deadline==pytest.approx(9.)
            clock.now += 3.
            clock.initialized = True
            return dict(status='ready',started=True)
        if recovery_seconds and len(calls)==3 and not clock.recovered:
            # Ordinary process reinitialization cost, not a blocked/expired
            # renderer experiment. Its actual cost is shared exactly once.
            assert clock.now+recovery_seconds<deadline
            clock.now += recovery_seconds
            clock.recovered = True
            return dict(status='ready',started=True)
        return dict(status='ready',started=False)
    def consider(svg,*,deadline):
        assert 0<deadline-clock.now<=2.+1e-9
        assert deadline<=18.
        calls.append(ET.fromstring(svg).get('family'))
        clock.now += .5
        return 100-len(calls)
    monkeypatch.setattr(refinement,'_actions',actions)
    report = refinement.fit_native_template('<svg/>',40,80,consider,deadline=18.,
        session=SimpleNamespace(reason=lambda:None),initial_loss=100.,bounded_evaluations=True,
        prepare_evaluation=prepare)
    setup_spent = 3.+recovery_seconds
    assert calls[:3]==['gradient','frame','band']
    # The old fixed reservation allowed only 3 seconds / 6 calls per family.
    # Reclaimed time allows all eight signed proposals here, even with recovery.
    assert len(calls)==24
    for family,stats in report['families'].items():
        assert stats['proposals']==calls.count(family)==8
        assert stats['allocated_seconds']==pytest.approx((18.-setup_spent)/3)
        assert stats['elapsed_seconds']==pytest.approx(4.)
    assert report['startup']['starts']==(2 if recovery_seconds else 1)
    assert report['startup']['elapsed_seconds']==pytest.approx(setup_spent)
    assert report['startup']['released_seconds']==pytest.approx(9.-setup_spent)
    assert (sum(s['allocated_seconds'] for s in report['families'].values())
            +report['startup']['elapsed_seconds'])==pytest.approx(18.)
    assert clock.now<18.
