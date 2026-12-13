"""Prepared checks; no real workers or conversions are started."""
from tools.cyclic_tests import order_key, remember, payload
from tools.manual_test_runner import write_json


def test_never_attempted_then_oldest_across_modules():
    history = {'a::old': {'finished_at': 1, 'status': 'passed'},
               'b::recent': {'finished_at': 9, 'status': 'passed'}}
    nodes = ['b::recent', 'a::old', 'z::new', 'a::new']
    assert sorted(nodes, key=lambda n: order_key(n, history)) == [
        'a::new', 'z::new', 'a::old', 'b::recent']


def test_failed_attempt_rotates_and_unstarted_retains_priority():
    history = {}
    remember(history, dict(nodeid='a', status='failed'), now=1)
    remember(history, dict(nodeid='b', status='not_run'), now=2)
    assert history['b']['attempts'] == 0
    assert order_key('b', history) < order_key('a', history)
    remember(history, dict(nodeid='a', status='passed'), now=3)
    assert history['a']['attempts'] == 2
    assert history['a']['finished_at'] == 3
    assert 'problem' not in history['a']


def test_web_failure_survives_restart_and_skip_until_success(tmp_path):
    history = {}
    remember(history, dict(nodeid='a', status='timeout', detail='<blocked>', log='worker.log'), now=1)
    remember(history, dict(nodeid='a', status='skipped'), now=2)
    write_json(tmp_path/'cycle-history.json', history)
    result = payload(tmp_path)
    assert result['attempted'] == 1
    assert result['failures'] == []
    assert result['blocked'][0]['status'] == 'timeout'
    assert result['blocked'][0]['detail'] == '<blocked>'
    remember(history, dict(nodeid='a', status='passed'), now=3)
    write_json(tmp_path/'cycle-history.json', history)
    assert payload(tmp_path)['failures'] == []
    assert payload(tmp_path)['blocked'] == []


def test_web_missing_and_corrupt_history_are_explicit(tmp_path):
    assert payload(tmp_path)['state']['status'] == 'not_started'
    (tmp_path/'cycle-history.json').write_text('{broken', encoding='utf-8')
    assert payload(tmp_path)['state']['status'] == 'error'


def test_web_partitions_legacy_problems_without_marking_blocked_cases_passed(tmp_path):
    history = {}
    for index, status in enumerate(('failed', 'error', 'timeout', 'not_run', 'blocked', 'passed')):
        remember(history, dict(nodeid=status, status=status, detail=status), now=index+1)
    # Old histories store a timeout under "problem" after a later skipped run.
    remember(history, dict(nodeid='timeout', status='skipped'), now=10)
    write_json(tmp_path/'cycle-history.json', history)
    result = payload(tmp_path)
    assert [r['nodeid'] for r in result['failures']] == ['error', 'failed']
    assert [r['nodeid'] for r in result['blocked']] == ['blocked', 'not_run', 'timeout']
    assert result['blocked'][-1]['status'] == 'timeout'
    assert result['attempted'] == 6
    assert not {r['nodeid'] for r in result['failures']} & {r['nodeid'] for r in result['blocked']}
