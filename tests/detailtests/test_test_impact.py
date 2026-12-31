import pytest
from tools.test_impact import SelectionBlocked
from tools.test_impact import select_tests


def write(root, path, text):
    target = root/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def test_transitive_imports_and_unrelated_tests(tmp_path):
    write(tmp_path, 'src/core.py', '')
    write(tmp_path, 'src/gui.py', 'from src import core')
    write(tmp_path, 'tests/test_gui.py', 'import src.gui')
    write(tmp_path, 'tests/test_other.py', '')
    tests = ['tests/test_gui.py', 'tests/test_other.py']
    assert select_tests(tmp_path, tests, {'src/core.py'})[0] == tests[:1]


def test_deleted_module_and_dynamic_text_reference(tmp_path):
    write(tmp_path, 'tests/test_old.py', 'load("old")')
    assert select_tests(tmp_path, ['tests/test_old.py'], {'src/old.py'})[0] == ['tests/test_old.py']


def test_infrastructure_unknown_sources_and_parse_errors_fall_back(tmp_path):
    tests = ['tests/test_a.py']
    write(tmp_path, tests[0], '')
    for changes in ({'tests/conftest.py'}, {'requirements.txt'}, {'src/uncovered.py'}, {'config/data.xml'}):
        with pytest.raises(SelectionBlocked):
            select_tests(tmp_path, tests, changes)
    write(tmp_path, 'src/broken.py', 'invalid syntax !')
    with pytest.raises(SelectionBlocked):
        select_tests(tmp_path, tests, {'tests/test_a.py'})


def test_changed_test_and_documentation_only(tmp_path):
    tests = ['tests/test_a.py', 'tests/test_b.py']
    for test in tests:
        write(tmp_path, test, '')
    assert select_tests(tmp_path, tests, {tests[0]})[0] == tests[:1]
    assert select_tests(tmp_path, tests, {'docs/testing.md'})[0] == []


def test_each_changed_source_needs_coverage(tmp_path):
    write(tmp_path, 'src/covered.py', '')
    write(tmp_path, 'src/uncovered.py', '')
    write(tmp_path, 'tests/test_a.py', 'import src.covered')
    tests = ['tests/test_a.py', 'tests/test_other.py']
    with pytest.raises(SelectionBlocked):
        select_tests(tmp_path, tests, {'src/covered.py', 'src/uncovered.py'})


def test_relative_import_tools_script_and_resource_dependencies(tmp_path):
    write(tmp_path, 'src/pkg/core.py', '')
    write(tmp_path, 'src/pkg/gui.py', 'from . import core')
    write(tmp_path, 'tools/worker.py', 'from src.pkg import gui')
    write(tmp_path, 'tests/test_worker.py', 'run(["python", "-m", "tools.worker"])')
    write(tmp_path, 'tests/test_other.py', '')
    tests = ['tests/test_worker.py', 'tests/test_other.py']
    assert select_tests(tmp_path, tests, {'src/pkg/core.py'})[0] == tests[:1]
    assert select_tests(tmp_path, tests, {'tools/worker.py'})[0] == tests[:1]
    write(tmp_path, 'src/pkg/core.py', 'read("settings.json")')
    assert select_tests(tmp_path, tests, {'config/settings.json'})[0] == tests[:1]


def test_short_names_in_comments_do_not_select_unrelated_modules(tmp_path):
    write(tmp_path, 'src/a.py', '')
    write(tmp_path, 'tests/test_a.py', 'import src.a')
    write(tmp_path, 'tests/test_other.py', '# a appears in ordinary prose')
    assert select_tests(tmp_path, ['tests/test_a.py', 'tests/test_other.py'], {'src/a.py'})[0] == ['tests/test_a.py']


def test_large_transitive_selection_requires_explicit_full_request(tmp_path):
    write(tmp_path, 'src/shared.py', '')
    tests = [f'tests/test_{i}.py' for i in range(26)]
    for test in tests:
        write(tmp_path, test, 'import src.shared')
    with pytest.raises(SelectionBlocked, match='26'):
        select_tests(tmp_path, tests, {'src/shared.py'})


def test_missing_snapshot_uses_git_working_changes_without_full_run(tmp_path, monkeypatch):
    from tools import test_impact as impact
    write(tmp_path, 'src/core.py', '')
    write(tmp_path, 'tests/test_core.py', 'import src.core')
    write(tmp_path, 'tests/test_other.py', '')
    calls = []
    def changes(root, ref):
        calls.append(ref)
        return {'src/core.py'}, 'fixed-commit'
    monkeypatch.setattr(impact, 'git_changes', changes)
    chosen, reason = select_tests(tmp_path, ['tests/test_core.py','tests/test_other.py'])
    assert chosen == ['tests/test_core.py'] and calls == ['HEAD']
    assert 'keine Gesamtfreigabe' in reason


def test_runner_blocks_unmapped_selection_before_starting_worker(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(runner, 'OUTPUT', tmp_path/'.tmp/manual-tests')
    monkeypatch.setattr(runner, 'fingerprint', lambda: 'same')
    (runner.OUTPUT).mkdir(parents=True)
    runner.write_json(runner.OUTPUT/'latest-new.json', dict(stage='new',status='passed',fingerprint='same',fingerprint_after='same'))
    def blocked(*args):
        raise SelectionBlocked('unmapped source')
    monkeypatch.setattr(runner, 'stage_files', blocked)
    monkeypatch.setattr(runner, 'run_file', lambda *a, **k: pytest.fail('worker must not start'))
    assert runner.run_stage('rest', dict(new=[],exclude_files=[],exclude_nodes=[])) == 2
    import json
    assert json.loads((runner.OUTPUT/'latest-rest.json').read_text())['status'] == 'selection_blocked'


def test_full_option_is_explicit_and_plan_never_starts_workers(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    seen = []
    monkeypatch.setattr(runner, 'load_plan', lambda: dict(new=[],exclude_files=[],exclude_nodes=[]))
    def files(stage, plan):
        seen.append((stage, plan.get('_full', False), plan.get('_base_ref')))
        return [], {}
    monkeypatch.setattr(runner, 'stage_files', files)
    monkeypatch.setattr(runner, 'run_file', lambda *a, **k: pytest.fail('plan started worker'))
    assert runner.main(['plan','--full','--base-ref','HEAD~1']) == 0
    assert seen == [('new',True,'HEAD~1'),('rest',True,'HEAD~1')]
