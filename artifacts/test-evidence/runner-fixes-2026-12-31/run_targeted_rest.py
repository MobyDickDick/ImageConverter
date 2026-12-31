"""Explicitly scoped rest verification using the existing locked manual runner."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools import manual_test_runner as runner

SELECTION = {
    'tests/detailtests/test_manual_test_runner.py': [],
    'tests/test_description_guided_conversion.py': [],
    'tests/test_storage_limits.py': [
        'tests/test_storage_limits.py::test_parent_owned_workspace_is_released_for_success_and_failed_worker',
        'tests/test_storage_limits.py::test_retained_worker_diagnostics_have_a_total_budget',
    ],
}

original_files, original_run, original_write = runner.stage_files, runner.run_file, runner.write_json


def files(stage, plan, root=runner.ROOT):
    allowed, new = original_files(stage, plan, root)
    if stage != 'rest':
        return allowed, new
    assert set(SELECTION) <= set(allowed)
    return list(SELECTION), new


def run(file, include, exclude, plan, folder, record, completed=(), **kwargs):
    return original_run(file, SELECTION[file], exclude, plan, folder, record, completed, **kwargs)


def write(path, value):
    if isinstance(value, dict) and value.get('stage') == 'rest':
        value.update(scope='targeted_existing_regressions', requested_nodes=SELECTION)
        if value.get('status') == 'passed':
            value['status'] = 'selected_passed'
    return original_write(path, value)


runner.stage_files, runner.run_file, runner.write_json = files, run, write
raise SystemExit(runner.main(['rest', '--report']))
