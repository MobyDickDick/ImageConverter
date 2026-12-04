"""Behavioral acceptance for the first SEARCH-ROUTES-03 model adapter."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from test_alarm_bell_runtime import DESCRIPTION, synthetic, render, error, alarm_bell_semantics
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, pixel_quality
from src.iCCModules.imageCompositeConverterAlarmBell import fit_alarm_bell, supports_alarm_bell
from src.iCCModules.imageCompositeConverterAlarmBellSearch import BellParameterAdapter
from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection


def registration(image, session, calls):
    def renderer(svg, width, height):
        root = ET.fromstring(svg)
        # Paint changes alone do not count as a different geometry.
        calls.append(tuple((node.tag.rsplit('}', 1)[-1], tuple(sorted(
            (key, value) for key, value in node.attrib.items()
            if key in {'d', 'cx', 'cy', 'rx', 'ry', 'width', 'height'})))
            for node in root.iter() if node.tag.rsplit('}', 1)[-1] in {'path', 'ellipse'}))
        return render(svg, width, height)
    session.bind_reference(image)
    with image_search(session):
        return fit_alarm_bell(image.shape[1], image.shape[0], description=DESCRIPTION,
                              image=image, render_fn=renderer, error_fn=error)


@pytest.mark.parametrize('seed', [17, 2**64-1])
def test_independent_positive_uses_shared_render_budget_and_keeps_model_checks(seed):
    image, calls = synthetic(blue=True), []
    original = image.copy()
    session = ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=seed, render_budget=1800)
    result = registration(image, session, calls)
    assert result is not None
    assert alarm_bell_semantics(result['svg']) == 1
    assert pixel_quality(image, result['rendered'])['passed']
    assert result['search_adapter']['name'] == 'alarm_bell_shared_v1'
    assert len(result['parameters']) == len(result['search_adapter']['parameter_names']) == 58
    assert result['evaluations'] == session.renderings == len(calls) <= 1746
    assert session.search_seed == seed and not session.validated
    np.testing.assert_array_equal(image, original)


def test_bad_analytic_start_explores_other_geometry_and_replays_full_seed(monkeypatch):
    from src.iCCModules import imageCompositeConverterAlarmBell as bell
    original = bell._wave_estimates
    def displaced(*args, **kwargs):
        p = np.asarray(original(*args, **kwargs)).reshape(4, 3, 2)
        p[:, :, 0] += .75
        return p.ravel().tolist()
    monkeypatch.setattr(bell, '_wave_estimates', displaced)
    image = synthetic(shift=2, blue=True)
    def run(seed):
        session = ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=seed, render_budget=1800)
        calls = []
        result = registration(image, session, calls)
        assert result is not None and result['error'] < result['initial_error']
        assert pixel_quality(image, result['rendered'])['passed']
        assert len(set(calls)) > 10
        return calls, result['svg'], session.render_sequence_sha256
    first = run(2**64-1)
    assert run(2**64-1) == first
    second = run(17)
    assert second[0] != first[0] and set(second[0]) != set(first[0])
    assert second[2] != first[2]


def test_supported_but_impossible_raster_is_exhausted_before_rendering():
    image = np.full((40, 42, 3), 255, np.uint8)
    session = ImageSearch(SearchPolicy(), seed=17, render_budget=32)
    session.bind_reference(image)
    with image_search(session):
        selection = ModelSelection(image, DESCRIPTION, render)
        outcome = selection.run([('bell', lambda: fit_alarm_bell(42, 40, description=DESCRIPTION,
            image=image, render_fn=render, error_fn=error), supports_alarm_bell(DESCRIPTION))])
    assert outcome.state == 'exhausted' and outcome.candidate is None
    assert selection.attempts == [dict(model='bell', state='exhausted', reason='no_candidate')]
    assert session.renderings == 0 and not session.validated
    assert not supports_alarm_bell(DESCRIPTION+' ohne Klöppel')
    with image_search(session):
        unsupported = ModelSelection(image, 'Ein Kreis.', render)
        outcome = unsupported.run([('bell', lambda: pytest.fail('unsupported fit was called'),
                                    supports_alarm_bell('Ein Kreis.'))])
    assert outcome.state == 'unsupported'
    assert unsupported.attempts[0]['reason'] == 'description_not_supported'


def test_render_limit_and_deadline_cover_registration_and_part_checks():
    image = synthetic()
    calls = []
    session = ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=17, render_budget=48)
    registration(image, session, calls)
    assert len(calls) == session.renderings <= 48
    assert not session.validated

    now = [0.]
    session = ImageSearch(SearchPolicy(seconds=.3, max_seconds=.3), clock=lambda: now[0],
                          seed=17, render_budget=1800)
    session.bind_reference(image)
    def slow(svg, w, h):
        now[0] += .11
        return render(svg, w, h)
    with image_search(session):
        result = fit_alarm_bell(42, 40, description=DESCRIPTION, image=image,
                                render_fn=slow, error_fn=error)
    assert result is None and session.reason() == 'time_limit'
    assert session.renderings == 3 and session.policy.max_seconds == .3


def test_adapter_rejects_nonfinite_parameters_and_keeps_neutral_shades_fixed():
    image = synthetic()
    session = ImageSearch(SearchPolicy(), seed=17, render_budget=1800)
    result = registration(image, session, [])
    adapter = BellParameterAdapter(42, 40, neutral=False)
    coordinates = adapter.encode(result['parameters'])
    assert adapter.valid(coordinates)
    broken = coordinates.copy()
    broken[34] = float('nan')
    assert not adapter.valid(broken)
    broken = coordinates.copy()
    broken[14] = -1
    assert not adapter.valid(broken)
    neutral = BellParameterAdapter(42, 40, neutral=True)
    assert not neutral.valid(coordinates)
