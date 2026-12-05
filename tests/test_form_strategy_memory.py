"""History can prioritize work, but cannot certify or reconstruct an output."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterFormMemory import FormMemory, thumbnail
from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration
from src.iCCModules.imageCompositeConverterFormModels import compare_form_models
from tests.test_form_model_comparison import model


# Two genuine supervised CLI starts include imports, export and independent
# rechecks. An acceptance timeout must fail instead of becoming an A5 xfail.
pytestmark = pytest.mark.per_test_timeout(90, fail_on_timeout=True)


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


def test_render_failures_remain_failed_observations_without_fake_success(tmp_path):
    path = tmp_path/'history.sqlite3'
    with search_configuration(mode='portfolio', budget=32, form_memory=path):
        assert compare_form_models([model('broken', 100)], image=IMAGE,
            render_fn=lambda *_: None, error_fn=lambda *_: pytest.fail('missing raster measured'),
            validate_fn=lambda _: pytest.fail('missing raster validated'), source='render_failure',
            family='square', description='square', render_budget=4) is None
    rows = snapshot(path)
    assert len(rows) == 1
    assert rows[0][4:8] == (1, 0, 0, 1)


def test_locked_history_does_not_wait_beyond_the_image_search(tmp_path):
    path = tmp_path/'history.sqlite3'
    memory(path)
    with sqlite3.connect(path) as locked:
        locked.execute('BEGIN EXCLUSIVE')
        result, calls = run(path)
        assert result['model_comparison']['satisfactory'] and calls
        assert result['model_comparison']['history']['status'] == 'unavailable'


def test_independent_worker_updates_are_transactional(tmp_path):
    path = tmp_path/'history.sqlite3'
    memory(path)
    def store(i):
        worker = memory(path, description=str(i))
        worker.save({'late': observation(True)}, {})
        return worker.binding, worker.status
    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(store, range(8)))
    # History has a deliberately short lock timeout. Under runner load a writer
    # may explicitly decline; every acknowledged write must still be complete.
    assert {status for _, status in states} <= {'ready', 'unavailable', 'write_unavailable'}
    accepted = {binding for binding, status in states if status == 'ready'}
    assert len(accepted) >= 2
    rows = snapshot(path)
    assert {row[0] for row in rows} == accepted
    assert all(row[4:7] == (1, 1, 0) for row in rows)


def test_simultaneous_identical_failed_starts_add_only_one_observation(tmp_path):
    path = tmp_path/'history.sqlite3'
    memory(path)
    def store(_):
        worker = memory(path)
        worker.save({'early': observation()}, {'early': [([180.], thumbnail(IMAGE+80))]})
        return worker.status
    with ThreadPoolExecutor(max_workers=4) as pool:
        states = list(pool.map(store, range(8)))
    assert set(states) <= {'ready', 'unavailable', 'write_unavailable'}
    assert states.count('ready') >= 2
    assert snapshot(path)[0][4] == 1


def test_cli_restarts_share_form_history_through_supervised_workers(tmp_path):
    import cv2
    from tests.test_right_disk_arrow_runtime import DESCRIPTION, INDEPENDENT
    from tools.run_plan_b_variations import render, measure_quality
    from tools.evaluate_disk_arrow_recheck import symbol_semantics
    from tools.evaluate_svg_text_baseline import render_librsvg
    image = render(INDEPENDENT, 104, 92)
    inputs = tmp_path/'input'
    inputs.mkdir()
    assert cv2.imwrite(str(inputs/'sample.png'), image)
    table = ET.Element('root')
    entry = ET.SubElement(table, 'entry', key='sample', kind='wurzelform')
    ET.SubElement(entry, 'beschreibung').text = DESCRIPTION
    ET.SubElement(ET.SubElement(entry, 'bilder'), 'bild').text = 'sample.png'
    descriptions = tmp_path/'descriptions.xml'
    ET.ElementTree(table).write(descriptions, encoding='utf-8')
    history = tmp_path/'shared.sqlite3'
    reports = []
    for seed in (42, 43):
        out = tmp_path/str(seed)
        log = tmp_path/(str(seed)+'.log')
        command = [sys.executable, '-u', '-m', 'src.imageCompositeConverter', str(inputs),
            '--descriptions-path', str(descriptions), '--output-dir', str(out),
            '--start', 'sample', '--end', 'sample', '--execution-mode', 'semantic-only',
            '--search-seed', str(seed), '--search-min-seconds', '0',
            '--search-seconds', '20', '--search-max-seconds', '25',
            '--form-memory', str(history), '--fail-on-batch-failures', '--log-file', str(log)]
        with (tmp_path/(str(seed)+'-stdout.log')).open('w', encoding='utf-8') as stream:
            completed = subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                stdout=stream, stderr=subprocess.STDOUT, timeout=90)
        assert completed.returncode == 0, log.read_text(encoding='utf-8', errors='replace')[-6000:]
        # Workers persist their events directly. Their stdout need not pass
        # through the supervising interpreter's optional console tee.
        events = [json.loads(line) for line in
                  (out/'search/progress.jsonl').read_text(encoding='utf-8').splitlines()]
        report = next(row for row in events if row.get('event') == 'form_model_comparison_finished')
        reports.append(report)
        assert report['history_policy'] == 'learned'
        assert report['history']['status'] == 'ready'
        vectors = list((out/'converted_svgs').glob('*.svg'))
        assert vectors
        svg = vectors[0].read_text(encoding='utf-8')
        assert symbol_semantics(svg, 'right') == 1
        assert measure_quality(image, svg)['satisfactory']
        assert measure_quality(image, svg, render_fn=render_librsvg)['satisfactory']
    assert reports[1]['history']['statistics']
    assert reports[0]['history']['binding'] == reports[1]['history']['binding']
    assert snapshot(history)
