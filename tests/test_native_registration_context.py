"""Actual render replay, budgets and immutable good results in native search."""
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
from src.iCCModules.imageCompositeConverterNativeRegistration import native_renderer, register_native
from tools.run_plan_b_variations import render


def svg(p):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="40">'
            f'<rect x="{p[0]:.5f}" y="{p[1]:.5f}" width="12" height="14" fill="#2868b0"/></svg>')


def attempt(seed, budget=256, repeat=False, clock=None):
    target = render(svg([10., 10.]), 48, 40)
    session = ImageSearch(SearchPolicy(seconds=30, max_seconds=30), seed=seed, render_budget=budget,
                          **({'clock': clock} if clock else {}))
    session.bind_reference(target)
    calls = []
    renderer = native_renderer(render, target)
    def measure(p):
        raster = renderer(svg(p), 48, 40)
        if raster is None:
            return None
        calls.append(tuple(p))
        return float(np.square(target.astype(float)-raster).mean()), svg(p), raster
    kwargs = dict(image=target, source='independent_rectangle', names=('left', 'top'), steps=[1.,1.],
                  valid=lambda p: 0 <= p[0] <= 36 and 0 <= p[1] <= 26, proposals=48)
    with image_search(session):
        poor = measure([20., 17.])
        result = register_native([20.,17.], poor, measure, **kwargs)
        first = list(calls)
        count = session.renderings
        if repeat:
            repeated = register_native([20.,17.], poor, measure, **kwargs)
            assert repeated[1][1] == result[1][1]
            assert session.renderings == count and session.render_cache_hits > 0
    return result, first, session


def test_full_unsigned_seed_replays_real_hypotheses_and_reuses_the_image_cache():
    first, calls, session = attempt(2**64-1, repeat=True)
    repeated, again, other = attempt(2**64-1)
    assert again == calls and other.render_sequence_sha256 == session.render_sequence_sha256
    changed, alternatives, _ = attempt(17)
    assert set(alternatives) != set(calls)
    baseline = float(np.square(render(svg([10.,10.]),48,40).astype(float)-
                               render(svg([20.,17.]),48,40)).mean())
    assert first[1][0] < baseline
    assert not session.validated and first[2]['scope'] == 'intermediate'


def test_native_continuation_cannot_allocate_a_second_render_budget():
    _, _, session = attempt(18, budget=8)
    assert session.renderings == 8 and session.reason() == 'render_limit'
    assert not session.validated


def test_already_good_analytic_bytes_are_preserved_without_proposals():
    target = render(svg([10.,10.]), 48, 40)
    session = ImageSearch(SearchPolicy(), seed=17, render_budget=32)
    with image_search(session):
        p, best, report = register_native([10.,10.], (0.,svg([10.,10.]),target),
            lambda p: pytest.fail('good analytic path must remain intact'), image=target,
            source='independent_rectangle', names=('left','top'), steps=[1.,1.])
    assert best[1] == svg([10.,10.]) and report['proposals'] == session.renderings == 0
