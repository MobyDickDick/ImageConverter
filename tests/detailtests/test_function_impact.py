import json

import pytest

from tools.test_function_impact import select_test_functions


def write(root, path, text):
    target = root/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def test_only_referencing_function_is_selected_in_mixed_module(tmp_path):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    write(tmp_path, 'tests/test_mix.py', 'from src.core import work\ndef test_used(): work()\ndef test_unrelated(): assert True')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_used']}


def test_transitive_helpers_are_resolved_per_function_across_modules(tmp_path):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    write(tmp_path, 'src/adapter.py', 'from .core import work\ndef related(): work()\ndef unrelated(): return 1')
    write(tmp_path, 'tests/helpers.py', 'from src.adapter import related\ndef helper(): related()')
    write(tmp_path, 'tests/test_mix.py', 'from tests.helpers import helper\nfrom src.adapter import unrelated\ndef test_used(): helper()\ndef test_other(): unrelated()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_used']}


def test_deferred_route_imports_keep_transitive_function_selection(tmp_path):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    write(tmp_path, 'src/adapter.py',
          "from src import dependencies\ncore = dependencies.deferred_module('src.core')\n"
          'def related(): core.work()\ndef unrelated(): return 1')
    write(tmp_path, 'tests/test_mix.py',
          'from src.adapter import related, unrelated\ndef test_used(): related()\ndef test_other(): unrelated()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_used']}


@pytest.mark.parametrize('mode', ['argument', 'usefixtures', 'autouse'])
def test_fixtures_include_dependencies_and_leave_unrelated_cases_out(tmp_path, mode):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    fixture = '@pytest.fixture'+('(autouse=True)' if mode == 'autouse' else '')
    decorator = '@pytest.mark.usefixtures("data")\n' if mode == 'usefixtures' else ''
    argument = 'data' if mode == 'argument' else ''
    write(tmp_path, 'tests/conftest.py', 'import pytest\nfrom src.core import work\n'+fixture+'\ndef data(): return work()')
    write(tmp_path, 'tests/test_mix.py', 'import pytest\n'+decorator+'def test_used('+argument+'): pass\ndef test_other(): pass')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    expected = ['tests/test_mix.py::test_used']
    if mode == 'autouse':
        expected.append('tests/test_mix.py::test_other')
    assert selected == {'tests/test_mix.py': expected}


def test_class_setup_and_parameterized_function_keep_valid_selectors(tmp_path):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    write(tmp_path, 'tests/test_mix.py', 'import pytest\nfrom src.core import work\nclass TestGroup:\n def setup_method(self): work()\n def test_one(self): pass\n def test_two(self): pass\n@pytest.mark.parametrize("x", [1, 2])\ndef test_param(x): work()\ndef test_other(): pass')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::TestGroup::test_one',
                                           'tests/test_mix.py::TestGroup::test_two', 'tests/test_mix.py::test_param']}


def test_imported_fixture_and_module_alias_are_resolved(tmp_path):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    write(tmp_path, 'tests/fixtures.py', 'import pytest\nimport src.core as core\n@pytest.fixture\ndef data(): return core.work()')
    write(tmp_path, 'tests/test_mix.py', 'from tests.fixtures import data\ndef test_used(data): pass\ndef test_other(): pass')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_used']}


@pytest.mark.parametrize('kind', ['hook', 'imported_autouse'])
def test_implicit_hooks_and_imported_autouse_cover_every_affected_case(tmp_path, kind):
    write(tmp_path, 'src/core.py', 'def work(): pass')
    if kind == 'hook':
        write(tmp_path, 'tests/conftest.py', 'from src.core import work\ndef pytest_runtest_setup(item): work()')
        imports = ''
    else:
        write(tmp_path, 'tests/shared.py', 'import pytest\nfrom src.core import work\n@pytest.fixture(autouse=True)\ndef implicit(): work()')
        imports = 'from tests.shared import implicit\n'
    write(tmp_path, 'tests/test_mix.py', imports+'def test_one(): pass\ndef test_two(): pass')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_one', 'tests/test_mix.py::test_two']}


def test_actual_worker_executes_selected_parameters_and_not_failing_neighbor(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    from pathlib import Path
    write(tmp_path, 'src/__init__.py', '')
    write(tmp_path, 'src/probe.py', 'def work(): return 7')
    text = ('import sys, pytest\nfrom pathlib import Path\n'
            'sys.path.insert(0, str(Path(__file__).resolve().parents[1]))\n'
            'from src.probe import work\n@pytest.mark.parametrize("x", [1, 2])\n'
            'def test_used(x): assert work() == 7\n'
            'def test_unrelated(): assert False, "must never run"\n')
    write(tmp_path, 'tests/test_probe.py', text)
    selected, _ = select_test_functions(tmp_path, ['tests/test_probe.py'], {'src/probe.py'})
    assert selected == {'tests/test_probe.py': ['tests/test_probe.py::test_used']}
    results = []
    runner.run_file('tests/test_probe.py', selected['tests/test_probe.py'], [],
                    dict(exclude_files=[], exclude_nodes=[]), tmp_path/'reports', results.append,
                    test_files=['--rootdir='+str(tmp_path), str(tmp_path/'tests/test_probe.py')])
    assert [r['nodeid'] for r in results] == ['tests/test_probe.py::test_used[1]', 'tests/test_probe.py::test_used[2]']
    assert all(r['status'] == 'passed' for r in results)


def test_runner_passes_exact_function_selection_to_existing_worker(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    from src import imageConverterTemporary
    output = tmp_path/'.tmp/manual-tests'
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(runner, 'OUTPUT', output)
    monkeypatch.setattr(runner, 'fingerprint', lambda: 'same')
    monkeypatch.setattr(imageConverterTemporary, 'clean_temporary', lambda *a, **kw: None)
    runner.write_json(output/'latest-new.json', dict(stage='new', status='passed', fingerprint='same', fingerprint_after='same'))
    node = 'tests/test_mix.py::test_used'
    plan = dict(new=[], exclude_files=[], exclude_nodes=[], _affected_nodes={'tests/test_mix.py': [node]})
    monkeypatch.setattr(runner, 'stage_files', lambda *a: (['tests/test_mix.py'], {}))
    received = []
    def worker(file, include, exclude, policy, folder, record, **kwargs):
        received.append(include)
        record(dict(nodeid=node, status='passed'))
    monkeypatch.setattr(runner, 'run_file', worker)
    assert runner.run_stage('rest', plan) == 0
    assert received == [[node]]
    report = json.loads((output/'latest-rest.json').read_text())
    assert report['selected_test_functions'] == {'tests/test_mix.py': [node]}


def test_collection_filter_excludes_unrelated_function_and_keeps_parameters(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from tools import manual_pytest_events as events
    selection = tmp_path/'selection.json'
    selection.write_text(json.dumps(dict(include=['tests/test_mix.py::test_used'], exclude=[], done=[],
                                        policy=dict(exclude_files=[],exclude_nodes=[]))))
    monkeypatch.setenv('MANUAL_TEST_SELECTION', str(selection))
    emitted = []
    monkeypatch.setattr(events, 'emit', lambda event, **kw: emitted.append((event, kw)))
    removed = []
    config = SimpleNamespace(hook=SimpleNamespace(pytest_deselected=lambda items: removed.extend(items)))
    items = [SimpleNamespace(nodeid=n) for n in ['tests/test_mix.py::test_used[1]',
        'tests/test_mix.py::test_used[2]', 'tests/test_mix.py::test_other']]
    events.pytest_collection_modifyitems(config, items)
    assert [i.nodeid for i in items] == ['tests/test_mix.py::test_used[1]', 'tests/test_mix.py::test_used[2]']
    assert [i.nodeid for i in removed] == ['tests/test_mix.py::test_other']
