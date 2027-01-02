import json

import pytest

from tools.test_function_impact import select_test_functions


def write(root, path, text):
    target = root/path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')


def test_selection_policy_edit_checks_runner_contracts_not_product_consumers(tmp_path):
    write(tmp_path,'tools/manual_test_plan.json','{}')
    write(tmp_path,'tools/manual_test_runner.py',"def policy(): return read('tools/manual_test_plan.json')")
    write(tmp_path,'tests/detailtests/test_function_impact.py','from tools.manual_test_runner import policy\ndef test_policy(): policy()')
    write(tmp_path,'tests/test_product.py','from tools.manual_test_runner import policy\ndef test_model(): policy()')
    files=['tests/detailtests/test_function_impact.py','tests/test_product.py']
    selected,_=select_test_functions(tmp_path,files,{'tools/manual_test_plan.json'})
    assert selected=={files[0]:[files[0]+'::test_policy']}


def test_class_body_execution_change_is_not_hidden_by_method_precision(tmp_path):
    before='class Service:\n if False: raise RuntimeError()\n def work(self): return 1'
    write(tmp_path,'src/core.py',before.replace('if False','if True'))
    write(tmp_path,'tests/test_mix.py','from src.core import Service\ndef test_used(): Service()\ndef test_other(): pass')
    selected,_=select_test_functions(tmp_path,['tests/test_mix.py'],{'src/core.py'},before_sources={'src/core.py':before})
    assert selected=={'tests/test_mix.py':['tests/test_mix.py::test_used']}


@pytest.mark.parametrize('value',[['invalid'],[dict(path='src/core.py',signatures=[],reason='scope',include=[])],
                                 [dict(path='src/core.py',signatures={},reason='scope',include='whole module')]])
def test_runner_rejects_malformed_contract_policy(tmp_path,value):
    from tools import manual_test_runner as runner
    path=tmp_path/'plan.json'
    path.write_text(json.dumps(dict(new=[],exclude_files=[],exclude_nodes=[],rest_contracts=value)),encoding='utf-8')
    with pytest.raises(ValueError,match='rest_contracts'):
        runner.load_plan(path)


def test_git_definition_basis_uses_the_actual_prechange_functions(tmp_path):
    import subprocess
    def git(*args):
        subprocess.run(['git',*args],cwd=tmp_path,check=True,capture_output=True)
    git('init','-b','test')
    write(tmp_path,'src/core.py','def work(): return 1\ndef other(): return 3')
    write(tmp_path,'tests/test_mix.py','from src.core import work,other\ndef test_work(): work()\ndef test_other(): other()')
    git('add','src/core.py','tests/test_mix.py')
    git('-c','user.name=Test fixture','-c','user.email=fixture@example.invalid','commit','-qm','fixture')
    write(tmp_path,'src/core.py','def work(): return 2\ndef other(): return 3')
    selected,_=select_test_functions(tmp_path,['tests/test_mix.py'],base_ref='HEAD')
    assert selected=={'tests/test_mix.py':['tests/test_mix.py::test_work']}


def test_deleted_definition_still_selects_its_surviving_callers(tmp_path):
    before='def work(): return 1\ndef other(): return 3'
    write(tmp_path,'src/core.py','def other(): return 3')
    write(tmp_path,'tests/test_mix.py','from src.core import work,other\ndef test_work(): work()\ndef test_other(): other()')
    selected,_=select_test_functions(tmp_path,['tests/test_mix.py'],{'src/core.py'},before_sources={'src/core.py':before})
    assert selected=={'tests/test_mix.py':['tests/test_mix.py::test_work']}


def test_cross_language_resource_edges_reach_the_real_script_wrapper(tmp_path):
    write(tmp_path,'web/app.js','const value=1;')
    write(tmp_path,'tests/gui.test.cjs',"load('../web/app.js')")
    write(tmp_path,'tests/test_gui.py',"def test_script(): run('gui.test.cjs')\ndef test_other(): pass")
    selected,_=select_test_functions(tmp_path,['tests/test_gui.py'],{'web/app.js'})
    assert selected=={'tests/test_gui.py':['tests/test_gui.py::test_script']}


def contract(root,path,before,includes):
    from tools.test_changed_symbols import source_signatures,current_signatures,changed_names
    old=source_signatures(before)
    current=current_signatures(root,path)
    names=changed_names(old,current)
    return dict(path=path,signatures={n:dict(before=old.get(n),after=current.get(n)) for n in names},
                include=includes,reason='Bounded API-compatible change; dedicated contract checked.')


def test_exact_contract_stops_consumer_expansion_but_not_changed_fixtures(tmp_path):
    before='def work(): return 1'
    write(tmp_path,'src/core.py','def work(): return 2')
    write(tmp_path,'src/consumer.py','from src.core import work\ndef use(): return work()')
    fixture='import pytest\n@pytest.fixture\ndef data(): return 1'
    write(tmp_path,'tests/conftest.py',fixture.replace('return 1','return 2'))
    write(tmp_path,'tests/test_mix.py','from src.core import work\nfrom src.consumer import use\ndef test_contract(): work()\ndef test_consumer(): use()\ndef test_fixture(data): pass')
    rule=contract(tmp_path,'src/core.py',before,['tests/test_mix.py::test_contract'])
    selected,_=select_test_functions(tmp_path,['tests/test_mix.py'],{'src/core.py','tests/conftest.py'},
        before_sources={'src/core.py':before,'tests/conftest.py':fixture},contracts=[rule])
    assert selected=={'tests/test_mix.py':['tests/test_mix.py::test_contract','tests/test_mix.py::test_fixture']}


@pytest.mark.parametrize('fault',['stale','unrelated','uncovered'])
def test_contract_rejects_drift_unrelated_tests_and_uncovered_definitions(tmp_path,fault):
    from tools.test_impact import SelectionBlocked
    before='def work(): return 1\ndef other(): return 3'
    write(tmp_path,'src/core.py',before.replace('return 1','return 2'))
    write(tmp_path,'tests/test_mix.py','from src.core import work,other\ndef test_contract(): work()\ndef test_other(): other()')
    rule=contract(tmp_path,'src/core.py',before,['tests/test_mix.py::test_contract'])
    if fault=='stale':
        write(tmp_path,'src/core.py',before.replace('return 1','return 4'))
    elif fault=='unrelated':
        rule['include']=['tests/test_mix.py::test_other']
    else:
        write(tmp_path,'src/core.py',before.replace('return 1','return 2').replace('return 3','return 4'))
        rule=contract(tmp_path,'src/core.py',before,['tests/test_mix.py::test_contract'])
    with pytest.raises(SelectionBlocked):
        select_test_functions(tmp_path,['tests/test_mix.py'],{'src/core.py'},before_sources={'src/core.py':before},contracts=[rule])


def test_blocked_plan_exports_function_candidates_without_lifting_limit(tmp_path, monkeypatch):
    from tools import manual_test_runner as runner
    from tools.test_impact import SelectionBlocked
    error = SelectionBlocked('large')
    error.changed_definitions = {'src/core.py': ['work']}
    error.selected_test_functions = {'tests/test_a.py': ['tests/test_a.py::test_used']}
    monkeypatch.setattr(runner, 'OUTPUT', tmp_path)
    monkeypatch.setattr(runner, 'load_plan', lambda: dict(new=[], exclude_files=[], exclude_nodes=[]))
    def blocked(*args):
        raise error
    monkeypatch.setattr(runner, 'stage_files', blocked)
    monkeypatch.setattr(runner, 'run_stage', lambda *a, **kw: pytest.fail('Plan must not execute tests'))
    assert runner.main(['plan']) == 2
    report = json.loads((tmp_path/'selection-review.json').read_text())
    assert report['status'] == 'selection_blocked'
    assert report['changed_definitions'] == error.changed_definitions
    assert report['selected_test_functions'] == error.selected_test_functions


@pytest.mark.parametrize('guard', ["__name__ == '__main__'", "'__main__' == __name__"])
def test_imports_do_not_execute_main_but_script_references_keep_cli_dependencies(tmp_path, guard):
    write(tmp_path, 'src/worker.py', 'def run(): pass')
    write(tmp_path, 'src/cli.py', 'from src.worker import run\ndef independent(): pass\ndef main(): run()\nif '+guard+':\n main()')
    write(tmp_path, 'tests/test_cli.py', 'from src.cli import independent\ndef test_import(): independent()\ndef test_script(): launch(["python", "-m", "src.cli"])')
    selected, _ = select_test_functions(tmp_path, ['tests/test_cli.py'], {'src/worker.py'})
    assert selected == {'tests/test_cli.py': ['tests/test_cli.py::test_script']}


def test_main_guard_else_branch_remains_an_import_dependency(tmp_path):
    write(tmp_path, 'src/worker.py', 'def run(): pass')
    write(tmp_path, 'src/cli.py', 'from src.worker import run\ndef independent(): pass\nif __name__ == "__main__":\n pass\nelse:\n run()')
    write(tmp_path, 'tests/test_cli.py', 'from src.cli import independent\ndef test_import(): independent()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_cli.py'], {'src/worker.py'})
    assert selected == {'tests/test_cli.py': ['tests/test_cli.py::test_import']}


@pytest.mark.parametrize('reference', ['src.core.unrelated()', 'src.core.unrelated.__name__'])
def test_qualified_attribute_roots_do_not_expand_to_whole_module(tmp_path, reference):
    write(tmp_path, 'src/core.py', 'from src.adapter import related\ndef work(): related()\ndef unrelated(): pass')
    write(tmp_path, 'src/adapter.py', 'def related(): pass')
    write(tmp_path, 'tests/test_mix.py', 'import src.core\nfrom src.adapter import related\ndef test_used(): related()\ndef test_other(): '+reference)
    # core.work is affected transitively; core.unrelated is independent.
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/adapter.py'})
    assert selected == {'tests/test_mix.py': ['tests/test_mix.py::test_used']}


@pytest.mark.parametrize('resource', ['artifacts/samples/new.svg', 'artifacts/samples/removed.svg'])
def test_directory_readers_cover_added_and_deleted_resources_per_function(tmp_path, resource):
    write(tmp_path, 'src/catalog.py', "from pathlib import Path\ndef load(): return list(Path('artifacts/samples').glob('*.svg'))\ndef other(): return 1")
    write(tmp_path, 'tests/test_catalog.py', 'from src.catalog import load, other\ndef test_catalog(): load()\ndef test_other(): other()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_catalog.py'], {resource})
    assert selected == {'tests/test_catalog.py': ['tests/test_catalog.py::test_catalog']}


def test_large_function_selection_stays_blocked_without_override(tmp_path, monkeypatch):
    from tools import test_function_impact as impact
    from tools.test_impact import SelectionBlocked
    monkeypatch.setattr(impact, 'MAX_AUTOMATIC_MODULES', 1)
    write(tmp_path, 'src/core.py', 'def work(): return 1')
    tests = ['tests/test_a.py', 'tests/test_b.py']
    for path in tests:
        write(tmp_path, path, 'from src.core import work\ndef test_used(): work()\ndef test_unrelated(): pass')
    with pytest.raises(SelectionBlocked) as blocked:
        select_test_functions(tmp_path, tests, {'src/core.py'})
    expected = {p: [p+'::test_used'] for p in tests}
    assert blocked.value.selected_test_functions == expected


def test_only_changed_definition_seeds_its_own_callers(tmp_path):
    before='def work(): return 1\ndef unrelated(): return 3'
    write(tmp_path, 'src/core.py', before.replace('return 1','return 2'))
    write(tmp_path, 'tests/test_mix.py', 'from src.core import work, unrelated\ndef test_used(): work()\ndef test_other(): unrelated()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'}, before_sources={'src/core.py':before})
    assert selected == {'tests/test_mix.py':['tests/test_mix.py::test_used']}


@pytest.mark.parametrize('target',['single','unpack','attribute'])
def test_literal_constant_change_does_not_mark_every_module_function(tmp_path,target):
    if target=='single':
        before='LIMIT=1\nOTHER=3\ndef work(): return LIMIT\ndef unrelated(): return OTHER'
        after=before.replace('LIMIT=1','LIMIT=2')
    elif target=='unpack':
        before='LIMIT,OTHER=(1,3)\ndef work(): return LIMIT\ndef unrelated(): return OTHER'
        after=before.replace('(1,3)','(2,3)')
    else:
        before='class Values: pass\nvalues=Values()\nvalues.LIMIT=1\ndef work(): return values.LIMIT\ndef unrelated(): return 3'
        after=before.replace('values.LIMIT=1','values.LIMIT=2')
    write(tmp_path, 'src/core.py', after)
    write(tmp_path, 'tests/test_mix.py', 'from src.core import work, unrelated\ndef test_used(): work()\ndef test_other(): unrelated()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'}, before_sources={'src/core.py':before})
    expected=['tests/test_mix.py::test_used']
    if target!='single':
        expected.append('tests/test_mix.py::test_other')
    assert selected == {'tests/test_mix.py':expected}


def test_assertion_edit_only_selects_changed_test_function(tmp_path):
    before='def test_changed(): assert 1\ndef test_other(): assert 3'
    write(tmp_path, 'tests/test_mix.py', before.replace('assert 1','assert 2'))
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'tests/test_mix.py'}, before_sources={'tests/test_mix.py':before})
    assert selected == {'tests/test_mix.py':['tests/test_mix.py::test_changed']}


def test_docstring_only_edit_does_not_change_executable_symbol_scope(tmp_path):
    before='"""Old docs."""\ndef work(): return 1'
    write(tmp_path, 'src/core.py', before.replace('Old docs','New docs'))
    write(tmp_path, 'tests/test_mix.py', 'from src.core import work\ndef test_used(): work()')
    selected, _ = select_test_functions(tmp_path, ['tests/test_mix.py'], {'src/core.py'}, before_sources={'src/core.py':before})
    assert selected == {}


def test_saved_symbol_basis_retains_transitive_fixture_dependencies(tmp_path):
    from tools.test_impact import capture_state, BASELINE_NAME
    write(tmp_path,'src/core.py','def work(): return 1\ndef unrelated(): return 2')
    write(tmp_path,'tests/test_mix.py','import pytest\nfrom src.core import work, unrelated\n@pytest.fixture\ndef data(): return work()\ndef test_used(data): pass\ndef test_other(): unrelated()')
    write(tmp_path,'.tmp/manual-tests/'+BASELINE_NAME,json.dumps(dict(status='passed',state=capture_state(tmp_path))))
    write(tmp_path,'src/core.py','def work(): return 3\ndef unrelated(): return 2')
    selected, _ = select_test_functions(tmp_path,['tests/test_mix.py'])
    assert selected == {'tests/test_mix.py':['tests/test_mix.py::test_used']}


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
