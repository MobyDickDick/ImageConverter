"""Explicitly scoped rest verification using the existing locked manual runner."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools import manual_test_runner as runner

SELECTION = {
    'tests/detailtests/test_cli_helpers.py': [],
    'tests/test_search_portfolio.py': [],
    'tests/test_seed_retry.py': [],
    'tests/test_primitive_evolution.py': [
        'tests/test_primitive_evolution.py::test_checkpoint_resumes_population_and_keeps_other_seeds_separate',
        'tests/test_primitive_evolution.py::test_loaded_success_is_rechecked_instead_of_trusting_saved_flags',
    ],
    'tests/test_current_svg_reuse.py': [
        'tests/test_current_svg_reuse.py::test_resized_explicit_template_survives_reselection_and_retry',
        'tests/test_current_svg_reuse.py::test_reloaded_explicit_template_wins_over_saved_and_approved_candidates',
        'tests/test_current_svg_reuse.py::test_explicit_template_is_used_despite_disabled_automatic_reuse',
        'tests/test_current_svg_reuse.py::test_worker_receives_explicit_sample_and_search_start_manifest',
        'tests/test_current_svg_reuse.py::test_removing_explicit_template_allows_a_fresh_start',
        'tests/test_current_svg_reuse.py::test_disabled_checkbox_runs_regular_converter_and_still_saves_improvement',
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
