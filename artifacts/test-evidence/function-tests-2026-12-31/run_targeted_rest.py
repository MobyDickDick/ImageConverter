"""Verify only existing functions connected to this runner/selector change."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools import manual_test_runner as runner
from tools.test_function_impact import select_test_functions

TESTS = ['tests/detailtests/test_test_impact.py',
         'tests/detailtests/test_test_impact_baseline.py',
         'tests/detailtests/test_manual_test_runner.py']
SELECTION, REASON = select_test_functions(runner.ROOT, TESTS,
    {'tools/manual_test_runner.py', 'tools/test_function_impact.py'})
original_files, original_write = runner.stage_files, runner.write_json

def files(stage, plan, root=runner.ROOT):
    if stage != 'rest':
        return original_files(stage, plan, root)
    new = {}
    for selector in plan['new']:
        new.setdefault(selector.split('::', 1)[0], []).append(selector)
    plan['_affected_nodes'] = SELECTION
    plan['_selection_reason'] = REASON
    return list(SELECTION), new

def write(path, value):
    if isinstance(value, dict) and value.get('stage') == 'rest':
        value.update(scope='targeted_existing_functions', requested_nodes=SELECTION)
        if value.get('status') == 'passed':
            value['status'] = 'selected_passed'
    return original_write(path, value)

runner.stage_files, runner.write_json = files, write
raise SystemExit(runner.main(['rest', '--report']))
