"""History can prioritize work, but cannot certify or reconstruct an output."""
from concurrent.futures import ThreadPoolExecutor
import sqlite3

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterFormMemory import FormMemory, thumbnail
from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration
from src.iCCModules.imageCompositeConverterFormModels import compare_form_models
from tests.test_form_model_comparison import model


IMAGE = np.full((16, 16, 3), 100, np.uint8)


def memory(path, **kwargs):
    options = dict(family='test:left', image=IMAGE, description='one square', version='test-v1')
    options.update(kwargs)
    return FormMemory(path, **options)


def observation(passed=False, preferred=False):
    return dict(passed=passed, preferred=preferred, renderings=12, seconds=.2)


def snapshot(path):
    with sqlite3.connect(path) as db:
        return db.execute('SELECT * FROM observations ORDER BY binding, model').fetchall()


def test_verified_family_strategy_is_ranked_on_an_unseen_image(tmp_path):
    path = tmp_path/'history.sqlite3'
    first = memory(path)
    first.save({'late': observation(True, True)}, {})
    unseen = memory(path, image=IMAGE+3)
    assert unseen.binding != first.binding
    assert [m['name'] for m in unseen.ordered([model('early', 180), model('late', 100)])] == ['late', 'early']
    assert unseen.failures == {}


@pytest.mark.parametrize('changed', [dict(image=IMAGE+1), dict(description='two squares'),
    dict(version='test-v2'), dict(family='test:right')])
def test_failed_regions_never_cross_pixels_description_direction_or_version(tmp_path, changed):
    path = tmp_path/'history.sqlite3'
    first = memory(path)
    first.save({'early': observation()}, {'early': [([180.], thumbnail(IMAGE+80))]})
    assert memory(path).avoids('early', [180.01], 1)
    assert not memory(path).avoids('early', [180.1], 1)
    assert not memory(path, **changed).avoids('early', [180.], 1)
    assert not memory(path).avoids('other_model', [180.], 1)


def test_identical_and_visually_near_failures_do_not_become_new_evidence(tmp_path):
    path = tmp_path/'history.sqlite3'
    first = memory(path)
    pixels = thumbnail(IMAGE+80)
    first.save({'early': observation()}, {'early': [([180.], pixels)]})
    previous = snapshot(path)
    repeated = memory(path)
    repeated.save({'early': observation()}, {'early': [([180.01], pixels+.2)]})
    assert snapshot(path) == previous
    assert repeated.report()['novel_failed_regions'] == 0
    assert repeated.report()['repeated_failed_regions'] == 1
    repeated.save({'early': observation()}, {'early': [([190.], pixels+10)]})
    assert snapshot(path)[0][4] == 2


def test_newly_verified_pass_counts_once_and_is_not_overwritten_by_failure(tmp_path):
    path = tmp_path/'history.sqlite3'
    saved = memory(path)
    saved.save({'late': observation()}, {})
    saved.save({'late': observation(True, True)}, {})
    before = snapshot(path)
    saved.save({'late': observation(True, True)}, {})
    saved.save({'late': observation()}, {})
    assert snapshot(path) == before
    assert before[0][5:7] == (1, 1)


def run(path, *, policy='learned', seed=1, validate=lambda svg: True, budget=32):
    calls = []
    def rendered(svg, *_):
        calls.append(svg)
        return np.full_like(IMAGE, float(svg.split(':')[1]))
    with search_configuration(mode='portfolio', seed=seed, budget=32,
            form_memory=path, form_history=policy):
        result = compare_form_models([model('early', 200), model('late', 100)],
            image=IMAGE, render_fn=rendered, error_fn=lambda a, b: float(np.square(a.astype(float)-b).mean()),
            validate_fn=validate, source='persistent_test', family='square', description='square',
            render_budget=budget, probe_renderings=2)
    return result, calls


def test_reopened_history_reorders_models_but_still_renders_and_validates(tmp_path):
    path = tmp_path/'history.sqlite3'
    before, _ = run(path)
    after, calls = run(path)
    assert before['model_comparison']['model_order'] == ['early', 'late']
    assert after['model_comparison']['model_order'] == ['late', 'early']
    assert calls and calls[0].startswith('late:')
    assert after['model_comparison']['satisfactory']
    rejected, _ = run(path, validate=lambda svg: not svg.startswith('late:'))
    assert rejected['model'] == 'early'
    assert not rejected['model_comparison']['satisfactory']


def test_fixed_control_does_not_read_create_or_write_history(tmp_path, monkeypatch):
    path = tmp_path/'not-created'/'history.sqlite3'
    monkeypatch.setattr(FormMemory, '__init__', lambda *_a, **_k: pytest.fail('history accessed'))
    result, _ = run(path, policy='fixed')
    assert result['model_comparison']['model_order'] == ['early', 'late']
    assert result['model_comparison']['history_policy'] == 'fixed'
    assert not path.parent.exists()


def test_repeat_failures_skip_regions_but_freshly_remeasure_initial_drafts(tmp_path):
    path = tmp_path/'history.sqlite3'
    for seed in (1, 2):
        result, calls = run(path, seed=seed, validate=lambda svg: not svg.startswith('late:'))
        assert result['model'] == 'early'
        assert any(svg == 'early:200.0' for svg in calls)
        assert any(svg == 'late:100.0' for svg in calls)
        assert not result['model_comparison']['satisfactory']
    assert result['model_comparison']['history']['skipped_failed_regions'] > 0


@pytest.mark.parametrize('budget', [1, 2, 7, 32])
def test_history_keeps_hard_budget_and_probes_alternatives(tmp_path, budget):
    path = tmp_path/'history.sqlite3'
    run(path, validate=lambda svg: not svg.startswith('late:'))
    result, calls = run(path, validate=lambda svg: not svg.startswith('late:'), budget=budget)
    assert len(calls) <= budget
    assert result['model_comparison']['renderings'] == len(calls)
    if budget >= 2:
        assert {c.split(':')[0] for c in calls} == {'early', 'late'}


def test_unwritable_or_corrupt_history_is_reported_without_breaking_search(tmp_path):
    path = tmp_path/'broken.sqlite3'
    path.write_text('damaged database', encoding='utf-8')
    result, calls = run(path)
    assert result['model_comparison']['satisfactory'] and calls
    assert result['model_comparison']['history']['status'] == 'unavailable'


def test_independent_worker_updates_are_transactional(tmp_path):
    path = tmp_path/'history.sqlite3'
    memory(path)
    def store(i):
        worker = memory(path, description=str(i))
        worker.save({'late': observation(True)}, {})
        return worker.status
    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(store, range(8)))
    assert set(states) == {'ready'}
    assert len(snapshot(path)) == 8
