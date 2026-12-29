"""Prepared scheduling regressions using ordinary, deterministic work costs.

No sleeping, stuck worker, renderer, conversion or timeout exception is used.
"""
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import pytest

from src import imageConverterNativeRefinement as native


def install_actions(monkeypatch,counts,*,invalid_negative_frame=False):
    clock = SimpleNamespace(now=0.)
    monkeypatch.setattr(native,'time',SimpleNamespace(monotonic=lambda:clock.now))
    def actions(svg,*args):
        root = ET.fromstring(svg)
        result = []
        for family,count in counts.items():
            for index in range(count):
                operation = (('gradient_offset' if index==count-1 else 'gradient_paint')
                             if family=='gradient' else family+'_width')
                def edit(delta,family=family,operation=operation):
                    if invalid_negative_frame and family=='frame' and delta<0:
                        clock.now += .05
                        raise ValueError('collapsed frame')
                    root.set('data-family',family)
                    root.set('data-operator',operation)
                result.append((operation,edit))
        return root,result
    monkeypatch.setattr(native,'_actions',actions)
    return clock


@pytest.mark.parametrize('invalid_frame',[False,True])
def test_many_expensive_gradient_actions_leave_time_for_frame_and_band(monkeypatch,invalid_frame):
    clock = install_actions(monkeypatch,dict(gradient=51,frame=1,band=1),
                            invalid_negative_frame=invalid_frame)
    calls = []
    costs = dict(gradient=.4,frame=.1,band=.1)
    def consider(svg):
        root = ET.fromstring(svg)
        family = root.get('data-family')
        # A frontier measurement is already provided. The first actual
        # evaluations must be edits of all three different scene regions.
        assert family in costs
        calls.append((family,root.get('data-operator')))
        clock.now += costs[family]
        return 100-len(calls)
    report = native.fit_native_template('<svg/>',40,80,consider,
        deadline=3.,session=SimpleNamespace(reason=lambda:None),initial_loss=100.)
    if invalid_frame:
        assert calls[0][0]=='gradient'
        assert {family for family,_ in calls[1:3]}=={'frame','band'}
    else:
        assert [family for family,_ in calls[:3]]==['gradient','frame','band']
    assert calls[0][1]=='gradient_offset'
    assert next(name for family,name in calls if family=='frame')=='frame_width'
    assert next(name for family,name in calls if family=='band')=='band_width'
    assert set(report['families'])=={'gradient','frame','band'}
    for family,stats in report['families'].items():
        assert stats['allocated_seconds']==pytest.approx(1.)
        assert stats['proposals']==sum(f==family for f,_ in calls)>0
        assert stats['elapsed_seconds']<=stats['allocated_seconds']+costs[family]+1e-9
    assert report['families']['gradient']['proposals']<report['families']['band']['proposals']
    assert report['families']['band']['proposals']==8
    assert report['families']['frame']['invalid']==(4 if invalid_frame else 0)
    assert report['proposals']==len(calls)
    assert report['accepted']==len(calls)


def test_only_present_family_gets_full_allowance_without_duplicate_frontier_render(monkeypatch):
    clock = install_actions(monkeypatch,dict(frame=1))
    calls = []
    def consider(svg):
        root = ET.fromstring(svg)
        assert root.get('data-family')=='frame'
        calls.append(svg)
        clock.now += .1
        return 100-len(calls)
    report = native.fit_native_template('<svg/>',40,80,consider,
        deadline=10.,session=SimpleNamespace(reason=lambda:None),initial_loss=100.)
    assert set(report['families'])=={'frame'}
    assert report['families']['frame']['allocated_seconds']==pytest.approx(10.)
    assert report['proposals']==len(calls)==8
    assert report['families']['frame']['attempts']==8


def test_bounded_completed_evaluations_keep_family_limits_and_reject_error_losses(monkeypatch):
    clock = install_actions(monkeypatch,dict(gradient=1,frame=1,band=1))
    calls = []
    def consider(svg,*,deadline):
        family = ET.fromstring(svg).get('data-family')
        assert clock.now < deadline <= 3.
        assert deadline-clock.now <= 1.+1e-9
        calls.append(family)
        clock.now += .1
        # An evaluator error must never win, even if it carries a low loss.
        return dict(status='error' if family=='gradient' else 'ok',loss=-len(calls))
    report = native.fit_native_template('<svg/>',40,80,consider,
        deadline=3.,session=SimpleNamespace(reason=lambda:None),initial_loss=100.,
        bounded_evaluations=True)
    assert calls[:3] == ['gradient','frame','band']
    assert report['families']['gradient']['accepted']==0
    assert report['families']['gradient']['errors']==calls.count('gradient')>0
    assert report['families']['frame']['accepted']>0
    assert report['families']['band']['accepted']>0
    assert report['accepted']==len(calls)-calls.count('gradient')
