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
    for changes in ({'tests/conftest.py'}, {'requirements.txt'}, {'src/uncovered.py'}, {'data.xml'}):
        assert select_tests(tmp_path, tests, changes)[0] == tests
    write(tmp_path, 'src/broken.py', 'invalid syntax !')
    assert select_tests(tmp_path, tests, {'tests/test_a.py'})[0] == tests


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
    assert select_tests(tmp_path, tests, {'src/covered.py', 'src/uncovered.py'})[0] == tests
