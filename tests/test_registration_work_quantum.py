"""A renderer's speed cannot arbitrarily truncate an improving native prefix."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
from src.iCCModules.imageCompositeConverterFilledSymbols import _register
from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration


def fit_with_renderer_cost(cost, *, seconds=10., budget=256):
    target = np.full((4,8,3),20,dtype=np.uint8)
    now, observed = [0.], []
    def build(parameters):
        values = ','.join(str(float(value)) for value in parameters)
        return '<svg width="8" height="4"><rect data-coordinates="'+values+'"/></svg>'
    def render(svg, width, height):
        values = np.array([float(value) for value in ET.fromstring(svg)[0].get('data-coordinates').split(',')])
        observed.append(values.tolist())
        now[0] += cost
        gray = np.clip(values.reshape(4,8)*20,0,255).astype(np.uint8)
        return np.repeat(gray[:,:,None],3,axis=2)
    session = ImageSearch(SearchPolicy(seconds=seconds,max_seconds=seconds),
                          seed=42, clock=lambda:now[0], render_budget=budget)
    # This is deliberately an intermediate registration, not a full-scene
    # semantic certification through an artificial renderer.
    session.bind_reference(np.full_like(target,201))
    with search_configuration(seed=42,seconds=seconds,max_seconds=seconds,budget=budget):
        with image_search(session):
            result = _register(np.zeros(32),32,build,lambda p:True,target,render,
                lambda a,b:float(np.square(a.astype(float)-b.astype(float)).mean()),
                'independent_native_coordinates', allow_portfolio=False,
                satisfactory_fn=lambda p,m:bool(np.allclose(p,1.)))
    return result, observed, session


def test_improving_coordinate_prefix_survives_a_slower_renderer():
    fast, fast_probes, _ = fit_with_renderer_cost(.005)
    slow, slow_probes, session = fit_with_renderer_cost(.05)
    np.testing.assert_allclose(fast['parameters'],np.ones(32))
    np.testing.assert_allclose(slow['parameters'],np.ones(32))
    assert fast_probes == slow_probes
    assert 2. < session.elapsed < session.limit
    assert slow['search_control']['stop_reason'] == 'satisfactory'
    assert not session.validated  # Intermediate work never certifies the image.


@pytest.mark.parametrize('seconds,budget,reason', [(1.,256,'time_limit'), (10.,32,'render_limit')])
def test_global_image_limits_override_the_local_work_quantum(seconds,budget,reason):
    result, probes, session = fit_with_renderer_cost(.05,seconds=seconds,budget=budget)
    assert session.reason() == reason
    assert session.renderings <= budget
    assert session.elapsed <= seconds+.051
    assert len(probes) < 65
    assert result is None or not np.allclose(result['parameters'],1.)


def test_intermediate_registration_does_not_reserve_full_scene_finalization_time():
    result, probes, session = fit_with_renderer_cost(.05, seconds=.4)
    assert len(probes) >= 8
    assert session.reason() == 'time_limit'
    assert session.elapsed <= .451
    assert not session.validated
    assert result is None or result['search_control']['stop_reason'] == 'time_limit'
