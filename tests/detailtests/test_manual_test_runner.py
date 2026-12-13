"""Prepared unit checks for selection, stage gating and progress journals.

No sleeping tests, deliberately hanging workers or conversion benchmarks.
"""
import json

import pytest

from tools.manual_test_runner import (
    EventTail, SECONDS, excluded_node, fingerprint, green_gate,
    matches_selector, stage_files, worker_environment, format_test_report,
)


@pytest.mark.parametrize('node,selector,expected', [
    ('tests/test_a.py::test_one[x]', 'tests/test_a.py::test_one', True),
    ('tests/test_a.py::test_one_more', 'tests/test_a.py::test_one', False),
    ('tests/test_a.py::Group::test_one', 'tests/test_a.py', True),
    ('tests/test_ab.py::test_one', 'tests/test_a.py', False),
])
def test_selection_preserves_case_and_parameter_boundaries(node,selector,expected):
    assert matches_selector(node,selector) is expected


def test_rest_omits_whole_new_modules_and_retains_other_cases_of_partial_modules(tmp_path):
    (tmp_path/'tests').mkdir()
    for name in ('test_a.py','test_b.py','test_c.py','test_plan_b.py','test_pytest_timeouts.py'):
        (tmp_path/'tests'/name).write_text('')
    plan = dict(new=['tests/test_a.py','tests/test_b.py::test_new'],
                exclude_files=['*plan_b*','*timeout*'],exclude_nodes=[])
    files,new = stage_files('rest',plan,tmp_path)
    assert files == ['tests/test_b.py','tests/test_c.py']
    assert new['tests/test_b.py'] == ['tests/test_b.py::test_new']


def test_mixed_module_partitions_added_cases_without_repeating_legacy_cases(tmp_path):
    (tmp_path/'tests').mkdir()
    (tmp_path/'tests/test_mixed.py').write_text('')
    plan=dict(new=['tests/test_mixed.py::test_added'],exclude_files=[],exclude_nodes=[])
    new_files,selectors=stage_files('new',plan,tmp_path)
    rest_files,_=stage_files('rest',plan,tmp_path)
    nodes=['tests/test_mixed.py::test_existing','tests/test_mixed.py::test_added[a]',
           'tests/test_mixed.py::test_added[b]','tests/test_mixed.py::test_added_before']
    added=[n for n in nodes if any(matches_selector(n,s) for s in selectors[new_files[0]])]
    previous=[n for n in nodes if not any(matches_selector(n,s) for s in selectors[rest_files[0]])]
    assert added==nodes[1:3]
    assert previous==[nodes[0],nodes[3]]
    assert set(added).isdisjoint(previous)
    assert set(added+previous)==set(nodes)


@pytest.mark.parametrize('status', ['running','failed','interrupted','passed'])
def test_rest_requires_a_completed_green_new_stage_with_matching_source(status):
    report = dict(stage='new',status=status,fingerprint='a',fingerprint_after='a')
    assert green_gate(report,'a') is (status=='passed')
    assert not green_gate(report,'changed')
    assert not green_gate(dict(report,fingerprint_after='changed'),'a')
    assert not green_gate(dict(report,stage='rest'),'a')


def test_journal_reads_each_complete_record_once_and_preserves_utf8(tmp_path):
    path = tmp_path/'events.jsonl'
    tail = EventTail(path)
    assert tail.read() == []
    record = json.dumps(dict(nodeid='test_ä',status='passed'),ensure_ascii=False).encode('utf-8')
    path.write_bytes(record[:-2])
    assert tail.read() == []
    with path.open('ab') as stream:
        stream.write(record[-2:]+b'\n')
    assert tail.read() == [dict(nodeid='test_ä',status='passed')]
    assert tail.read() == []


def test_manual_worker_has_no_old_short_limits_or_automatic_archive_refresh(monkeypatch,tmp_path):
    monkeypatch.setenv('RUN_HEAVY_CONVERSION_TESTS','1')
    monkeypatch.setenv('RECHECK_SATISFACTORY_ARCHIVE','1')
    env = worker_environment(tmp_path/'selection.json',tmp_path/'events.jsonl')
    assert SECONDS == 300
    assert env['IMAGE_CONVERTER_MANUAL_TESTS'] == '1'
    assert env['PYTEST_PER_TEST_TIMEOUT_SECONDS'] == '0'
    assert 'RUN_HEAVY_CONVERSION_TESTS' not in env
    assert 'RECHECK_SATISFACTORY_ARCHIVE' not in env


def test_fingerprint_tracks_source_and_selection_while_ignoring_bytecode(tmp_path):
    for directory in ('src','tests','tools'):
        (tmp_path/directory).mkdir()
    source = tmp_path/'src/a.py'
    source.write_text('first')
    first = fingerprint(tmp_path)
    cache = tmp_path/'src/__pycache__'
    cache.mkdir()
    (cache/'a.pyc').write_bytes(b'cache')
    assert fingerprint(tmp_path) == first
    source.write_text('changed')
    assert fingerprint(tmp_path) != first
    second = fingerprint(tmp_path)
    (tmp_path/'tools/manual_test_plan.json').write_text('{}')
    assert fingerprint(tmp_path) != second


def test_exclusions_are_explicit_without_hiding_geometry_tests():
    policy = dict(exclude_files=['*plan_b*','*workbench*','*timeout*'],
                  exclude_nodes=['*::test_*plan_b*','*::test_*workbench*'])
    assert excluded_node('tests/detailtests/test_pytest_timeouts.py::test_guard',policy)
    assert excluded_node('tests/test_a.py::test_plan_b_expansion',policy)
    assert not excluded_node('tests/test_adaptive_conversion_search.py::test_global_deadline',policy)


def test_final_report_shows_failures_skips_and_the_current_run_folder():
    report = dict(stage='new',status='failed',folder='current-run/new',
                  counts=dict(passed=4,failed=1,skipped=1),results=[
                      dict(status='failed',nodeid='test_bad',detail='Fehlerursache',log='current/pytest.log',artifacts='current/artifacts'),
                      dict(status='skipped',nodeid='test_optional',detail='optionale Abhängigkeit fehlt')])
    text = format_test_report(report)
    assert 'new / failed' in text and 'passed: 4' in text
    assert 'skipped: 1' in text and 'test_optional' in text
    assert 'Fehlerursache' in text and 'current/pytest.log' in text
    assert 'Testdaten: current/artifacts' in text
    assert 'current-run/new' in text


def test_report_flag_keeps_stage_gate_and_exit_status(monkeypatch):
    from tools import manual_test_runner as runner
    calls=[]
    monkeypatch.setattr(runner,'load_plan',lambda:{})
    def stage(name,plan,*,show_report=False):
        calls.append((name,show_report))
        return 1
    monkeypatch.setattr(runner,'run_stage',stage)
    assert runner.main(['all','--report'])==1
    assert calls==[('new',True)]


def test_skipped_test_reason_survives_the_pytest_event_log():
    from types import SimpleNamespace
    from tools.manual_pytest_events import report_details
    skipped=SimpleNamespace(when='setup',longrepr='optionales Modul fehlt',failed=False,skipped=True)
    assert 'optionales Modul fehlt' in report_details([skipped])


def test_failed_worker_keeps_generated_evidence_next_to_its_log(tmp_path,monkeypatch):
    from pathlib import Path
    from tools import manual_test_runner as runner
    evidence=[]
    def fake_worker(command,*,env,**kwargs):
        # Simulate the child protocol without starting a process or a test.
        artifact_root=Path(next(arg.split('=',1)[1] for arg in command if arg.startswith('--basetemp=')))
        artifact_root.mkdir(parents=True)
        saved=artifact_root/'observed-result.svg'
        saved.write_text('<svg/>',encoding='utf-8')
        evidence.append(saved)
        node='tests/test_example.py::test_conversion'
        events=[dict(event='collected',nodes=[node]),dict(event='start',nodeid=node),
                dict(event='finish',nodeid=node,status='failed',detail='quality gate',seconds=1.)]
        Path(env['MANUAL_TEST_EVENTS']).write_text(''.join(json.dumps(event)+'\n' for event in events),encoding='utf-8')
        class Completed:
            returncode=1
            def poll(self):
                return self.returncode
        return Completed()
    monkeypatch.setattr(runner.subprocess,'Popen',fake_worker)
    results=[]
    runner.run_file('tests/test_example.py',[],[],{},tmp_path,results.append)
    assert len(results)==1 and results[0]['status']=='failed'
    assert evidence[0].read_text(encoding='utf-8')=='<svg/>'
    assert evidence[0].parent==Path(results[0]['log']).parent/'artifacts'
