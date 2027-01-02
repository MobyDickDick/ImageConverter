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


def test_exact_rest_mapping_omits_fully_new_modules_and_retains_old_neighbors(tmp_path,monkeypatch):
    from tools import manual_test_runner as runner
    from tools import test_function_impact as impact
    (tmp_path/'tests').mkdir()
    for name in ('test_added.py','test_mixed.py'):
        (tmp_path/'tests'/name).write_text('')
    monkeypatch.setattr(runner,'ROOT',tmp_path)
    selected={'tests/test_added.py':['tests/test_added.py::test_new'],
              'tests/test_mixed.py':['tests/test_mixed.py::test_added','tests/test_mixed.py::test_existing']}
    monkeypatch.setattr(impact,'select_test_functions',lambda *a,**kw:(selected,'exact'))
    plan=dict(new=['tests/test_added.py::test_new','tests/test_mixed.py::test_added'],exclude_files=[],exclude_nodes=[])
    files,_=runner.stage_files('rest',plan,tmp_path)
    assert files==['tests/test_mixed.py']
    assert plan['_affected_nodes']=={'tests/test_mixed.py':['tests/test_mixed.py::test_existing']}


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
    record = json.dumps(dict(nodeid='test_ÃƒÂ¤',status='passed'),ensure_ascii=False).encode('utf-8')
    path.write_bytes(record[:-2])
    assert tail.read() == []
    with path.open('ab') as stream:
        stream.write(record[-2:]+b'\n')
    assert tail.read() == [dict(nodeid='test_ÃƒÂ¤',status='passed')]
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
                      dict(status='skipped',nodeid='test_optional',detail='optionale AbhÃƒÂ¤ngigkeit fehlt')])
    text = format_test_report(report)
    assert 'new / failed' in text and 'passed: 4' in text
    assert 'skipped: 1' in text and 'test_optional' in text
    assert 'Fehlerursache' in text and 'current/pytest.log' in text
    assert 'Testdaten: current/artifacts' in text
    assert 'current-run/new' in text


def test_report_flag_keeps_stage_gate_and_exit_status(monkeypatch):
    from types import SimpleNamespace
    from tools import manual_test_runner as runner, start_web_server
    calls=[]
    monkeypatch.setattr(runner,'load_plan',lambda:{})
    monkeypatch.setattr(start_web_server, 'acquire_lock', lambda _: SimpleNamespace(close=lambda: None))
    def stage(name,plan,*,show_report=False,failed_only=False):
        assert not failed_only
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
        (artifact_root/'worker.log').write_text('quality gate evidence',encoding='utf-8')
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
    assert not evidence[0].exists()  # Generated images are disposable, including failures.
    attempt = Path(results[0]['log']).parent
    assert 'quality gate evidence' in (attempt/'conversion-diagnostics.txt').read_text()
    assert not json.loads((attempt/'test-data-retention.json').read_text())['artifacts_retained']


@pytest.mark.parametrize('statuses,expected', [
    (['passed'], 'passed'),
    (['passed', 'timeout'], 'incomplete'),
    (['not_run'], 'incomplete'),
    (['skipped'], 'incomplete'),
    (['passed', 'failed', 'timeout'], 'failed'),
    (['error'], 'failed'),
])
def test_stage_classifies_incomplete_separately_from_failed(statuses, expected):
    from tools.manual_test_runner import stage_status
    assert stage_status([dict(status=status) for status in statuses]) == expected


def test_atomic_json_retries_sharing_violation_with_a_private_temporary_file(tmp_path, monkeypatch):
    from pathlib import Path
    from tools import manual_test_runner as runner
    target = tmp_path/'history.json'
    target.write_text('{"old": true}', encoding='utf-8')
    # A stale temporary file from another writer must not be overwritten.
    stale = tmp_path/'history.json.tmp'
    stale.write_text('other writer', encoding='utf-8')
    replace = Path.replace
    attempts = []
    def transient(source, destination):
        attempts.append(source)
        if len(attempts) < 3:
            assert json.loads(target.read_text(encoding='utf-8')) == {'old': True}
            raise PermissionError('sharing violation')
        return replace(source, destination)
    monkeypatch.setattr(Path, 'replace', transient)
    monkeypatch.setattr(runner.time, 'sleep', lambda _: None)
    runner.write_json(target, {'new': 'ÃƒÂ¤'})
    assert json.loads(target.read_text(encoding='utf-8')) == {'new': 'ÃƒÂ¤'}
    assert len(attempts) == 3 and len(set(attempts)) == 1
    assert attempts[0] != stale and not attempts[0].exists()
    assert stale.read_text(encoding='utf-8') == 'other writer'


def test_atomic_json_preserves_previous_history_on_permanent_denial(tmp_path, monkeypatch):
    from pathlib import Path
    from tools import manual_test_runner as runner
    target = tmp_path/'history.json'
    target.write_text('{"old": true}', encoding='utf-8')
    def denied(*_):
        raise PermissionError('locked')
    monkeypatch.setattr(Path, 'replace', denied)
    monkeypatch.setattr(runner.time, 'sleep', lambda _: None)
    with pytest.raises(PermissionError):
        runner.write_json(target, {'new': True})
    assert json.loads(target.read_text(encoding='utf-8')) == {'old': True}
    assert list(tmp_path.iterdir()) == [target]


def test_history_retry_keeps_journal_results_and_unrelated_entries(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    history = tmp_path/'cycle-history.json'
    runner.write_json(history, {'untouched': dict(nodeid='untouched', status='failed', finished_at=1)})
    write = runner.write_json
    calls = []
    def transient(path, value):
        calls.append(path)
        if len(calls) == 1:
            raise PermissionError('locked history')
        return write(path, value)
    monkeypatch.setattr(runner, 'write_json', transient)
    journal = runner.ResultJournal(tmp_path, history)
    journal.record(dict(nodeid='a', status='passed'))
    assert journal.pending and journal.history_error
    assert json.loads(journal.path.read_text(encoding='utf-8'))['nodeid'] == 'a'
    journal.record(dict(nodeid='b', status='failed'))
    saved = json.loads(history.read_text(encoding='utf-8'))
    assert set(saved) == {'untouched', 'a', 'b'}
    assert saved['a']['attempts'] == 1 and saved['b']['attempts'] == 1
    assert saved['untouched']['status'] == 'failed'
    assert not journal.pending and journal.history_error is None
    assert len(journal.path.read_text(encoding='utf-8').splitlines()) == 2


def test_locked_history_does_not_abort_modules_or_invent_test_failures(tmp_path, monkeypatch):
    from pathlib import Path
    from tools import manual_test_runner as runner
    monkeypatch.setattr(runner, 'OUTPUT', tmp_path)
    monkeypatch.setattr(runner, 'fingerprint', lambda: 'stable')
    monkeypatch.setattr(runner, 'stage_files', lambda *_: (['a.py', 'b.py'], {'a.py': [], 'b.py': []}))
    write = runner.write_json
    def locked_history(path, value):
        if path.name == 'cycle-history.json':
            raise PermissionError('locked history')
        return write(path, value)
    monkeypatch.setattr(runner, 'write_json', locked_history)
    visited = []
    def completed(file, include, exclude, plan, folder, record, **kwargs):
        visited.append(file)
        record(dict(nodeid=file+'::test_one', status='passed'))
    monkeypatch.setattr(runner, 'run_file', completed)
    assert runner.run_stage('new', {}) == 1
    report = json.loads((tmp_path/'latest-new.json').read_text(encoding='utf-8'))
    assert visited == ['a.py', 'b.py']
    assert report['counts'] == {'passed': 2}
    assert report['logging_errors'] and report['status'] == 'failed'
    assert len((Path(report['folder'])/'results.jsonl').read_text(encoding='utf-8').splitlines()) == 2


@pytest.mark.parametrize('stage', ['new', 'rest'])
def test_manual_stages_share_the_history_writer_lock(stage, tmp_path, monkeypatch):
    from tools import manual_test_runner as runner, start_web_server
    monkeypatch.setattr(runner, 'OUTPUT', tmp_path)
    monkeypatch.setattr(runner, 'load_plan', lambda: {})
    locks = []
    def busy(path):
        locks.append(path)
        return None
    monkeypatch.setattr(start_web_server, 'acquire_lock', busy)
    def unexpected(*args, **kwargs):
        raise AssertionError('A second stage must not start while history is locked')
    monkeypatch.setattr(runner, 'run_stage', unexpected)
    assert runner.main([stage]) == 2
    assert locks == [tmp_path/'rest.lock']



@pytest.mark.parametrize('scenario,expected_code,expected_status', [
    ('empty_new',0,'passed'),
    ('empty_rest',3,'incomplete'),
    ('selected_module_without_results',3,'incomplete'),
    ('empty_new_with_source_change',1,'failed'),
])
def test_empty_stage_success_is_limited_to_an_unchanged_empty_new_plan(scenario,expected_code,expected_status,tmp_path,monkeypatch):
    from tools import manual_test_runner as runner
    monkeypatch.setattr(runner,'OUTPUT',tmp_path)
    plan=dict(new=[],exclude_files=[],exclude_nodes=[])
    stage='rest' if scenario=='empty_rest' else 'new'
    if scenario=='empty_new_with_source_change':
        versions=iter(['before','after'])
        monkeypatch.setattr(runner,'fingerprint',lambda:next(versions))
    else:
        monkeypatch.setattr(runner,'fingerprint',lambda:'before')
    if stage=='rest':
        runner.write_json(tmp_path/'latest-new.json',dict(stage='new',status='passed',
            fingerprint='before',fingerprint_after='before',results=[],counts={}))
    files=[]
    new={}
    if scenario=='selected_module_without_results':
        files=['tests/test_selected.py']
        plan['new']=files.copy()
        new={files[0]:files.copy()}
    monkeypatch.setattr(runner,'stage_files',lambda *args:(files,new))
    calls=[]
    monkeypatch.setattr(runner,'run_file',lambda *args,**kwargs:calls.append(args[0]))
    assert runner.run_stage(stage,plan)==expected_code
    report=json.loads((tmp_path/f'latest-{stage}.json').read_text(encoding='utf-8'))
    assert report['status']==expected_status
    assert calls==files
    assert report['counts'].get('passed',0)==0
    if scenario=='empty_new_with_source_change':
        assert report['counts']=={'error':1}
        assert report['results'][0]['nodeid']=='source_state'
    else:
        assert report['results']==[] and report['counts']=={}
    assert runner.green_gate(report,report['fingerprint_after']) is (scenario=='empty_new')



@pytest.mark.parametrize('destination',['summary.json','latest-new.json'])
def test_empty_new_stage_report_write_failure_cannot_release_rest(destination,tmp_path,monkeypatch):
    from tools import manual_test_runner as runner
    monkeypatch.setattr(runner,'OUTPUT',tmp_path)
    monkeypatch.setattr(runner,'fingerprint',lambda:'unchanged')
    monkeypatch.setattr(runner,'run_file',lambda *args,**kwargs:pytest.fail('test worker started'))
    plan=dict(new=[],exclude_files=[],exclude_nodes=[])
    write=runner.write_json
    def reject_final_report(path,value):
        if path.name==destination and value.get('status')=='passed':
            raise PermissionError('final report unavailable')
        return write(path,value)
    monkeypatch.setattr(runner,'write_json',reject_final_report)
    with pytest.raises(PermissionError,match='final report unavailable'):
        runner.run_stage('new',plan)
    latest=json.loads((tmp_path/'latest-new.json').read_text(encoding='utf-8'))
    assert latest['status']=='running'
    assert not runner.green_gate(latest,'unchanged')
    assert runner.run_stage('rest',plan)==2
    assert not (tmp_path/'latest-rest.json').exists()


@pytest.mark.parametrize('permanent', [False, True])
def test_workspace_cleanup_denial_does_not_replace_test_results(tmp_path, monkeypatch, permanent):
    from tools import test_workspace as workspace
    original = workspace.shutil.rmtree
    calls = []
    owned = []
    def denied(path, **kwargs):
        calls.append(path)
        if permanent or len(calls) < 2:
            raise PermissionError('Windows handle still open')
        return original(path, **kwargs)
    monkeypatch.setattr(workspace.shutil, 'rmtree', denied)
    monkeypatch.setattr(workspace.time, 'sleep', lambda _: None)
    try:
        with workspace.worker_workspace(tmp_path/'attempt', {}) as artifacts:
            owned.append(artifacts.parent)
            artifacts.mkdir()
        report = json.loads((tmp_path/'attempt/test-data-retention.json').read_text())
        assert report['artifacts_retained'] is permanent
        assert bool(report['cleanup_error']) is permanent
        assert len(calls) == (5 if permanent else 2)
    finally:
        for root in owned:
            if root.exists():
                original(root)


def test_workspace_cleanup_removes_readonly_owned_file(tmp_path):
    import stat
    from tools.test_workspace import worker_workspace
    with worker_workspace(tmp_path/'attempt', {}) as artifacts:
        artifacts.mkdir()
        file = artifacts/'readonly.svg'
        file.write_text('<svg/>')
        file.chmod(stat.S_IREAD)
    assert not artifacts.parent.exists()
