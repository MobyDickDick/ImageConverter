"""Prepared deterministic scheduling checks; no external renderer or worker."""
from types import SimpleNamespace

import numpy as np

from src.iCCModules.imageCompositeConverterSearchCycle import SearchCycle


def test_failed_incumbent_does_not_force_extra_exploration():
    # 20% is a probability, not an additional forced restart every fifth turn.
    cycle = SearchCycle(rng=SimpleNamespace(random=lambda: .99))
    phases = [cycle.next(has_incumbent=True) for _ in range(31)]
    assert phases == ['local'] * 31


def run_schedule(monkeypatch, seed):
    from src import imageConverterDraftSearch as module
    from src import imageConverterSample as samples
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as metrics
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE

    image = np.full((32, 32, 3), 255, dtype='uint8')
    initial = '<svg width="32" height="32"><circle cx="16" cy="16" r="8" fill="gray"/></svg>'
    old = [initial.replace('cx="16"', f'cx="{8+i/100}"') for i in range(200)]
    program = module.declared_program('Ein Kreis.')
    base = np.full((1, STRIDE), .5)
    base[0, :4] = [.5, .5, .5, .5]
    proposals, rendered, published = [], [], []
    steps = dict(count=0)

    class BoundedCycle(SearchCycle):
        def next(self, **options):
            steps['count'] += 1
            return super().next(**options)

    quality = dict(normalized_mse=.1, foreground_mse=.1, foreground_iou=.5,
                   edge_alignment=.5, passed=False)
    def render(svg, width, height):
        rendered.append(svg)
        return image.copy()

    def observe(program, values, *args, **kwargs):
        proposals.append(np.asarray(values).copy())
        return original_svg(program, values, *args, **kwargs)

    original_svg = module.program_svg
    monkeypatch.setattr(module, 'SearchCycle', BoundedCycle)
    monkeypatch.setattr(module, 'time', SimpleNamespace(
        time=lambda: 2. if steps['count'] >= 128 else 0., monotonic=lambda: 0.))
    monkeypatch.setattr(module, 'hypotheses', lambda *args: [(program, base.copy()) for _ in range(100)])
    monkeypatch.setattr(module, 'program_svg', observe)
    monkeypatch.setattr(samples, 'render_svg', render)
    monkeypatch.setattr(metrics, 'vector_candidate_quality', lambda *args: quality.copy())
    monkeypatch.setattr(portfolio, 'current_search', lambda: None)
    monkeypatch.setattr(module.shutil, 'which', lambda *args: None)
    # An installed Windows renderer must not turn this scheduler check into
    # an external render. Both fake render paths return the same image.
    encoded = module.cv2.imencode('.png', image)[1].tobytes()
    monkeypatch.setattr(module.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(stdout=encoded))
    row = dict(svg=old[-1], mse=.1)
    report = module.search(image, 'Ein Kreis.', deadline=1., seed=seed,
        initial_svg=initial, initial_svgs=old,
        historical_observations=[row]*100,
        consider=lambda svg,q: published.append(svg), progress=lambda _: None)
    return report, proposals, rendered, published


def test_archive_cannot_preempt_fresh_layouts_and_repeated_rows_have_no_extra_weight(monkeypatch):
    report, proposals, rendered, published = run_schedule(monkeypatch, 17)
    assert proposals, report
    assert len(rendered) < 200  # Archive is interleaved, never drained up front.
    assert report['operators']['random_layout'] > 0
    assert report['historical_observations'] == 1
    assert report['duplicate_history_observations'] == 99
    assert report['strategies']['free']['proposals'] > 0
    assert report['strategies']['local']['proposals'] > 0
    assert report['starting_models'] == 1
    assert len(published) == 1  # Equal/poor proposals cannot replace the baseline.


def test_seed_changes_first_fresh_layout_and_same_seed_replays_it(monkeypatch):
    with monkeypatch.context() as patch:
        _, first, _, _ = run_schedule(patch, 17)
    with monkeypatch.context() as patch:
        _, second, _, _ = run_schedule(patch, 43)
    with monkeypatch.context() as patch:
        _, replay, _, _ = run_schedule(patch, 17)
    assert first and second and replay
    assert not np.array_equal(first[0], second[0])
    np.testing.assert_array_equal(first[0], replay[0])


def test_saved_alternatives_receive_attempts_with_an_active_template(monkeypatch):
    report, proposals, rendered, published = run_schedule(monkeypatch, 17)
    assert report['operators']['initial'] > 0
    assert any('cx="8.' in svg for svg in rendered)
    assert report['operators']['random_layout'] > 0
    assert len(rendered) < 200
