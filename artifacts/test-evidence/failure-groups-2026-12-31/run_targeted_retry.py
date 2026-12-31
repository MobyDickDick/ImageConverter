"""Exact reported-failure functions plus bounded negative and collection checks."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools import manual_test_runner as runner
SELECTION = {'tests/detailtests/test_cli_helpers.py': ['tests/detailtests/test_cli_helpers.py::test_optional_log_capture_impl_writes_stdout_and_stderr', 'tests/detailtests/test_cli_helpers.py::test_tee_text_io_flush_ignores_closed_streams'], 'tests/test_ac0920_archive_runtime.py': ['tests/test_ac0920_archive_runtime.py::test_small_q_disk_retains_export_renders_at_render_limit'], 'tests/test_description_statement_register.py': ['tests/test_description_statement_register.py::test_register_keeps_source_text_objects_and_three_statuses', 'tests/test_description_statement_register.py::test_ambiguous_or_unknown_statements_block_approval_but_preserve_draft', 'tests/test_description_statement_register.py::test_independent_count_is_not_taken_from_compiler', 'tests/test_description_statement_register.py::test_missing_diagonal_blocks_approval_without_consulting_pixel_score', 'tests/test_description_statement_register.py::test_wrong_triangle_contact_is_not_accepted_as_a_pixel_match', 'tests/test_description_statement_register.py::test_form_symmetry_does_not_silently_prove_colour_symmetry', 'tests/test_description_statement_register.py::test_reference_derivation_and_pixel_colour_are_explicit', 'tests/test_description_statement_register.py::test_cli_uses_only_supplied_description_table_and_keeps_open_svg', 'tests/test_description_statement_register.py::test_pixel_passing_export_cannot_approve_an_open_statement', 'tests/test_description_statement_register.py::test_shared_relation_contract_survives_geometry_mutation_and_ranks_bad_contact_last', 'tests/test_description_statement_register.py::test_square_handle_and_shared_apex_are_checked_as_one_contact_assignment', 'tests/test_description_statement_register.py::test_uncompiled_overlap_is_visible_and_cannot_be_approved', 'tests/test_description_statement_register.py::test_xml_reference_resolution_precedes_geometry_and_exposes_cycles', 'tests/test_description_statement_register.py::test_unrecognized_curve_is_unchecked_not_a_proven_missing_object'], 'tests/test_colored_symmetric_circle_lines.py': ['tests/test_colored_symmetric_circle_lines.py::test_original_description_and_anonymous_route_preserve_all_claims', 'tests/test_colored_symmetric_circle_lines.py::test_independent_colored_sources_in_both_axes', 'tests/test_colored_symmetric_circle_lines.py::test_real_worker_and_independent_renderer']}
original_files, original_write = runner.stage_files, runner.write_json

def files(stage, plan, root=runner.ROOT):
    if stage != 'rest':
        return original_files(stage, plan, root)
    new = {}
    for selector in plan['new']:
        new.setdefault(selector.split('::', 1)[0], []).append(selector)
    plan['_affected_nodes'] = SELECTION
    plan['_selection_reason'] = 'Reported failure functions, direct safety regressions and previously blocked collection witnesses; no whole-module fallback.'
    return list(SELECTION), new

def write(path, value):
    if isinstance(value, dict) and value.get('stage') == 'rest':
        value.update(scope='logging_and_complete_colour_contract_retry', requested_nodes=SELECTION)
        if value.get('status') == 'passed':
            value['status'] = 'selected_passed'
    return original_write(path, value)

runner.stage_files, runner.write_json = files, write
raise SystemExit(runner.main(['rest', '--report']))
