import json

import pytest

from tools import test_impact as impact


def write(root, path, text):
    target = root/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def save_baseline(root):
    path = root/'.tmp/manual-tests'/impact.BASELINE_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(status='passed', state=impact.capture_state(root),
                                   report='successful-run')), encoding='utf-8')
    return path


def test_snapshot_detects_edits_additions_deletions_without_git(tmp_path):
    write(tmp_path, 'src/old.py', 'original')
    write(tmp_path, 'src/removed.py', '')
    save_baseline(tmp_path)
    write(tmp_path, 'src/old.py', 'modified')
    write(tmp_path, 'src/new.py', '')
    (tmp_path/'src/removed.py').unlink()
    assert impact.changed_files(tmp_path) == {'src/old.py', 'src/removed.py', 'src/new.py'}
    save_baseline(tmp_path)
    assert impact.changed_files(tmp_path) == set()


def test_missing_corrupt_and_changed_environment_select_all(tmp_path, monkeypatch):
    tests = ['tests/test_a.py', 'tests/test_b.py']
    write(tmp_path, tests[0], '')
    # A temporary root nested in a CI checkout must not inherit that checkout's
    # HEAD as if it were this deliberately unversioned test repository.
    def no_git(*args, **kwargs):
        raise impact.SelectionBlocked('No Git basis in this fixture')
    monkeypatch.setattr(impact, 'git_changes', no_git)
    with pytest.raises(impact.SelectionBlocked):
        impact.select_tests(tmp_path, tests)
    path = save_baseline(tmp_path)
    path.write_text('{broken', encoding='utf-8')
    with pytest.raises(impact.SelectionBlocked):
        impact.select_tests(tmp_path, tests)
    save_baseline(tmp_path)
    monkeypatch.setattr(impact, 'environment_signature', lambda: {'python': 'different'})
    with pytest.raises(impact.SelectionBlocked):
        impact.select_tests(tmp_path, tests)


def test_new_selectors_do_not_invalidate_baseline_but_exclusions_do(tmp_path):
    plan = dict(new=[], exclude_files=[], exclude_nodes=[])
    write(tmp_path, 'tools/manual_test_plan.json', json.dumps(plan))
    save_baseline(tmp_path)
    plan['new'] = ['tests/test_added.py']
    write(tmp_path, 'tools/manual_test_plan.json', json.dumps(plan))
    assert impact.changed_files(tmp_path) == set()
    plan['exclude_nodes'] = ['tests/test_a.py::test_one']
    write(tmp_path, 'tools/manual_test_plan.json', json.dumps(plan))
    assert impact.changed_files(tmp_path) == {'tools/manual_test_plan.json'}


def test_only_affected_tests_run_after_a_successful_snapshot(tmp_path):
    write(tmp_path, 'src/core.py', 'VALUE = 1')
    write(tmp_path, 'tests/test_core.py', 'from src import core')
    write(tmp_path, 'tests/test_other.py', '')
    tests = ['tests/test_core.py', 'tests/test_other.py']
    save_baseline(tmp_path)
    assert impact.select_tests(tmp_path, tests)[0] == []
    write(tmp_path, 'src/core.py', 'VALUE = 2')
    assert impact.select_tests(tmp_path, tests)[0] == tests[:1]


@pytest.mark.parametrize('changes', [
    {'stage': 'new'}, {'status': 'failed'}, {'status': 'incomplete'},
    {'status': 'interrupted'}, {'status': 'selected_passed'},
    {'scope': 'previous_failures'}, {'logging_errors': ['disk full']},
    {'fingerprint_after': 'changed'},
])
def test_incomplete_or_partial_reports_never_advance_baseline(changes):
    report = dict(stage='rest', status='passed', scope='affected_since_last_success',
                  fingerprint='same', fingerprint_after='same', folder='run')
    report.update(changes)
    assert impact.baseline_candidate(report, {'files': {}}, {'files': {}}) is None


@pytest.mark.parametrize('outcome', ['passed', 'bootstrap', 'failed', 'interrupted', 'retry', 'write_error', 'mutated'])
def test_runner_persists_only_successful_stable_rest(tmp_path, monkeypatch, outcome):
    from tools import manual_test_runner as runner
    from src import imageConverterTemporary
    write(tmp_path, 'src/a.py', 'VALUE = 1')
    output = tmp_path/'.tmp/manual-tests'
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(runner, 'OUTPUT', output)
    monkeypatch.setattr(imageConverterTemporary, 'clean_temporary', lambda *a, **kw: None)
    fingerprint = runner.fingerprint
    monkeypatch.setattr(runner, 'fingerprint', lambda: fingerprint(tmp_path))
    monkeypatch.setattr(runner, 'stage_files', lambda *args: (['tests/test_a.py'], {}))
    baseline = save_baseline(tmp_path)
    original = baseline.read_bytes()
    if outcome == 'bootstrap':
        baseline.unlink()
    write(tmp_path, 'src/a.py', 'VALUE = 2')
    current = runner.fingerprint()
    runner.write_json(output/'latest-new.json', dict(stage='new', status='passed',
                      fingerprint=current, fingerprint_after=current))
    if outcome == 'retry':
        runner.write_json(output/'latest-rest.json', dict(results=[
            dict(nodeid='tests/test_a.py::test_one', status='failed')]))
    def worker(file, include, exclude, plan, folder, record, **kwargs):
        if outcome == 'interrupted':
            raise KeyboardInterrupt
        if outcome == 'mutated':
            write(tmp_path, 'src/a.py', 'VALUE = 3')
        record(dict(nodeid=file+'::test_one', status='failed' if outcome == 'failed' else 'passed'))
    monkeypatch.setattr(runner, 'run_file', worker)
    if outcome == 'write_error':
        save = runner.write_json
        def rejected(path, value):
            if path == baseline:
                raise PermissionError('baseline locked')
            return save(path, value)
        monkeypatch.setattr(runner, 'write_json', rejected)
    code = runner.run_stage('rest', dict(new=[], exclude_files=[], exclude_nodes=[]),
                            failed_only=outcome == 'retry')
    if outcome in {'passed', 'bootstrap'}:
        assert code == 0
        assert impact.changed_files(tmp_path) == set()
        assert baseline.read_bytes() != original
        # An unchanged follow-up can finish without running any existing tests.
        monkeypatch.setattr(runner, 'stage_files', lambda *args: ([], {}))
        monkeypatch.setattr(runner, 'run_file', lambda *a, **kw: pytest.fail('unchanged test rerun'))
        assert runner.run_stage('rest', dict(new=[], exclude_files=[], exclude_nodes=[])) == 0
    else:
        assert baseline.read_bytes() == original
        assert code == (0 if outcome == 'retry' else 1)
