from __future__ import annotations

import csv
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from tools.review_conversion_quality import (
    QualityRecord,
    build_boundary_conversion_command,
    build_quality_ranking,
    normalized_mse,
    review_variant,
    select_plan_b_candidates,
    select_threshold_boundary_triple,
    select_top_error_cases,
    variants_csv,
    write_reports,
)


def _read_committed_validation_log(variant: str) -> str:
    candidates = (
        Path("artifacts/converted_images/reports") / f"{variant}_element_validation.log",
        Path("artifacts/converted_images/reports/reports") / f"{variant}_element_validation.log",
        (
            Path("artifacts/converted_images/reports/conversion_bestlist_snapshots")
            / f"{variant}_element_validation.log"
        ),
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate.read_text(encoding="utf-8")
    searched = ", ".join(str(candidate) for candidate in candidates)
    raise AssertionError(
        f"Missing committed validation log for {variant}; searched: {searched}"
    )


def _read_committed_bestlist_snapshot(variant: str) -> dict[str, object]:
    candidates = (
        Path("artifacts/converted_images/reports/conversion_bestlist_snapshots") / f"{variant}.json",
        Path("artifacts/converted_images/reports/reports/conversion_bestlist_snapshots") / f"{variant}.json",
    )
    for candidate in candidates:
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    searched = ", ".join(str(candidate) for candidate in candidates)
    raise AssertionError(
        f"Missing committed bestlist snapshot for {variant}; searched: {searched}"
    )


def _committed_mean_delta2(variant: str, fallback: float) -> float:
    snapshot = _read_committed_bestlist_snapshot(variant)
    value = snapshot.get("mean_delta2")
    if value is None:
        return fallback
    return float(value)


def _review_committed_snapshot(variant: str, *, source: str) -> QualityRecord:
    """Review the immutable bestlist SVG, not a newer mutable batch output."""
    return review_variant(
        variant,
        source=source,
        svg_dirs=(Path("artifacts/converted_images/reports/conversion_bestlist_snapshots"),),
    )


def _assert_normalized_mse_matches_mean_delta2(record: QualityRecord) -> None:
    assert record.mean_delta2 is not None
    assert record.normalized_mse is not None
    assert record.normalized_mse == pytest.approx(record.mean_delta2 / (3 * 255 * 255))


def _record(
    variant: str,
    mse: float | None,
    *,
    source: str,
    status: str = "ok",
    width: int = 25,
    height: int = 25,
) -> QualityRecord:
    return QualityRecord(
        variant=variant,
        source=source,
        image_path=f"images/{variant}.jpg",
        svg_path=f"svgs/{variant}.svg",
        width=width,
        height=height,
        mean_delta2=None if mse is None else mse * 3 * 255 * 255,
        normalized_mse=mse,
        status=status,
    )


def test_normalized_mse_uses_three_channel_rgb_range() -> None:
    image = np.zeros((2, 2, 3), dtype=np.uint8)
    rendered = np.full((2, 2, 3), 255, dtype=np.uint8)

    mean_delta2, mse = normalized_mse(image, rendered)

    assert mean_delta2 == 3 * 255 * 255
    assert mse == 1.0


def test_select_plan_b_candidates_prioritizes_failed_success_then_compact_diffs() -> None:
    successful = [
        _record("AC_GOOD", 0.01, source="successful_conversion"),
        _record("AC_BAD", 0.06, source="successful_conversion"),
        _record("AC_MISSING", None, source="successful_conversion", status="missing_pair"),
    ]
    diffs = [
        _record("AC_DIFF_HIGH", 0.3, source="diff_inventory"),
        _record("AC_DIFF_LOW", 0.04, source="diff_inventory"),
        _record("AC_DIFF_LARGE", 0.4, source="diff_inventory", width=100, height=100),
        _record("AC_DIFF_sia", 0.5, source="diff_inventory"),
    ]

    selected = select_plan_b_candidates(
        successful,
        diffs,
        threshold=0.05,
        max_candidates=3,
        max_image_area=3_200,
    )

    assert [record.variant for record in selected] == [
        "AC_MISSING",
        "AC_BAD",
        "AC_DIFF_HIGH",
    ]


def test_default_plan_b_candidate_area_includes_medium_icons() -> None:
    diffs = [_record("AC_MEDIUM_ICON", 0.20, source="diff_inventory", width=80, height=80)]

    selected = select_plan_b_candidates([], diffs, threshold=0.05, max_candidates=1)

    assert [record.variant for record in selected] == ["AC_MEDIUM_ICON"]


def test_quality_ranking_and_boundary_triple_select_threshold_neighbors() -> None:
    records = [
        _record("AC_FAIL_2", 0.09, source="diff_inventory"),
        _record("AC_PASS_1", 0.01, source="diff_inventory"),
        _record("AC_FAIL_1", 0.06, source="diff_inventory"),
        _record("AC_PASS_2", 0.04, source="diff_inventory"),
    ]

    ranking = build_quality_ranking(records)
    boundary = select_threshold_boundary_triple(records, threshold=0.05)

    assert [record.variant for record in ranking] == [
        "AC_PASS_1",
        "AC_PASS_2",
        "AC_FAIL_1",
        "AC_FAIL_2",
    ]
    assert [record.variant for record in boundary] == [
        "AC_PASS_2",
        "AC_FAIL_1",
        "AC_FAIL_2",
    ]


def test_boundary_conversion_command_runs_three_isolated_ranges() -> None:
    records = [
        _record("AC_PASS_2", 0.04, source="diff_inventory"),
        _record("AC_FAIL_1", 0.06, source="diff_inventory"),
        _record("AC_FAIL_2", 0.09, source="diff_inventory"),
    ]

    command = build_boundary_conversion_command(records, iterations=96)

    assert command.startswith("for variant in AC_PASS_2 AC_FAIL_1 AC_FAIL_2; do ")
    assert "--iterations 96" in command
    assert "--start $variant --end $variant" in command
    assert "ICC_FORCE_RECONVERT=1" in command

def test_select_top_error_cases_ranks_reproducible_mean_delta2() -> None:
    records = [
        _record("AC_SMALL", 0.01, source="successful_conversion"),
        _record("AC_MISSING", None, source="successful_conversion", status="missing_pair"),
        _record("AC_LARGE", 0.30, source="diff_inventory"),
        _record("AC_MEDIUM", 0.20, source="diff_inventory"),
    ]

    selected = select_top_error_cases(records, max_cases=2)

    assert [record.variant for record in selected] == ["AC_LARGE", "AC_MEDIUM"]


def test_write_reports_keeps_candidate_priority_machine_readable(tmp_path: Path) -> None:
    successful = [_record("AC_BAD", 0.06, source="successful_conversion")]
    diffs = [_record("AC_DIFF", 0.2, source="diff_inventory")]

    summary = write_reports(
        tmp_path,
        successful,
        diffs,
        [successful[0], diffs[0]],
        threshold=0.05,
        max_image_area=3_200,
    )

    assert summary["metrics"]["selected_candidates"] == 2
    assert summary["metrics"]["top_error_cases"] == 2
    assert summary["metrics"]["ranked_records"] == 2
    assert summary["metrics"]["boundary_triple_records"] == 2
    report = json.loads((tmp_path / "conversion_quality_review_v2.json").read_text())
    assert [item["variant"] for item in report["selected_candidates"]] == [
        "AC_BAD",
        "AC_DIFF",
    ]
    rows = list(csv.DictReader((tmp_path / "plan_b_candidate_triage_v1.csv").open()))
    assert [row["priority"] for row in rows] == ["1", "2"]
    top_rows = list(csv.DictReader((tmp_path / "top_reproducible_error_cases_v1.csv").open()))
    assert [row["rank"] for row in top_rows] == ["1", "2"]
    ranking_rows = list(csv.DictReader((tmp_path / "conversion_quality_ranking_v1.csv").open()))
    assert [row["rank"] for row in ranking_rows] == ["1", "2"]
    boundary_rows = list(csv.DictReader((tmp_path / "plan_b_boundary_triple_v1.csv").open()))
    assert [row["boundary_role"] for row in boundary_rows] == ["first_failing", "second_failing"]
    assert (tmp_path / "plan_b_boundary_conversion_command.sh").read_text().startswith("for variant in AC_BAD AC_DIFF")
    assert variants_csv(summary["boundary_triple"]) == "AC_BAD,AC_DIFF"


def test_ac0022_committed_dual_arrow_svg_preserves_native_geometry_below_review_gate() -> None:
    record = _review_committed_snapshot("AC0022", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 36
    assert record.height == 111
    assert record.mean_delta2 == pytest.approx(2219.031982421875)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    snapshot = _read_committed_bestlist_snapshot("AC0022")
    assert snapshot["params"]["mode"] == "dual_arrow_badge"
    assert snapshot["error_per_pixel"] < 0.006

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    # The edited snapshot uses native pipes and arrowheads, not mask rectangles.
    root = ET.fromstring(svg)
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    pipes = root.findall('svg:path', ns)
    arrows = root.findall('svg:polygon', ns)
    assert len(pipes) == 3
    assert len(arrows) == 2
    assert {node.get('class') for node in pipes} == {'blue pipe', 'red pipe'}
    assert {node.get('id') for node in arrows} == {'polygon3-8', 'polygon3-8-5'}
    assert 'stroke: #006fb0' in svg and 'stroke: #ff0000' in svg
    assert root.find('.//svg:image', ns) is None


def test_ac0820_l_committed_svg_preserves_co2_badge_quality() -> None:
    record = _review_committed_snapshot("AC0820_L", source="successful_conversion")

    assert record.status == "ok"
    assert record.width == 30
    assert record.height == 30
    assert record.mean_delta2 is not None
    assert record.mean_delta2 == pytest.approx(
        _committed_mean_delta2("AC0820_L", 8237.646484375)
    )
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert svg.count("<circle") == 1
    assert svg.count("<line") == 1
    assert ">CO</text>" in svg
    assert ">2</text>" in svg


def test_ac0531_1_s_committed_svg_preserves_flap_primitives_and_quality() -> None:
    record = _review_committed_snapshot("AC0531_1_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 20
    assert record.height == 40
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0531_1_S", 4837.7900390625))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert svg.count("<line") >= 1
    assert "<svg" in svg
    assert 'fill="' in svg


def test_ac0502_1_m_committed_svg_preserves_rotated_flap_quality() -> None:
    record = _review_committed_snapshot("AC0502_1_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 60
    assert record.height == 30
    assert record.mean_delta2 == pytest.approx(3044.2978515625)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert svg.count("<line") == 1
    assert svg.count("<circle") == 1
    assert 'x1="0.5" y1="0.5" x2="59" y2="29"' in svg
    assert 'stroke="#e5e5e4"' in svg
    assert 'fill="#ec' in svg


def test_ac0403_1_m_committed_svg_preserves_rotated_pump_circle_quality() -> None:
    record = review_variant("AC0403_1_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 30
    assert record.height == 30
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0403_1_M", 4297.87890625))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert svg.count("<circle") == 1
    assert 'fill="#dcdcdc"' in svg
    assert 'stroke="#707070"' in svg


def test_ac0253_1_committed_svg_preserves_rotated_pump_quality() -> None:
    record = _review_committed_snapshot("AC0253_1", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 31
    assert record.height == 31
    assert record.mean_delta2 == pytest.approx(3327.90625)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert svg.count("<ellipse") == 1
    assert svg.count("<polygon") == 1
    assert 'id="pump_circle"' in svg
    assert 'id="pump_triangle"' in svg


def test_ac0150_2_committed_svg_preserves_saturated_chevron_quality() -> None:
    record = _review_committed_snapshot("AC0150_2", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 40
    assert record.height == 80
    assert record.mean_delta2 == pytest.approx(800.9109497070312)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    # The current native chevron consists of two filled polygon arms.
    root = ET.fromstring(svg)
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    arms = root.findall('.//svg:polygon', ns)
    assert len(arms) == 2
    assert all(node.get('fill') == '#d6edd3' for node in arms)
    assert root.find('.//svg:linearGradient[@id="relationalPaint"]', ns) is not None
    assert root.find('.//svg:rect[@fill="url(#relationalPaint)"]', ns) is not None
    assert root.find('.//svg:rect[@stroke="#77967a"]', ns) is not None
    assert root.find('.//svg:image', ns) is None


def test_ac0551_1_m_committed_svg_preserves_chevron_quality() -> None:
    record = review_variant("AC0551_1_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 30
    assert record.height == 60
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0551_1_M", 4518.55712890625))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<svg" in svg
    assert 'stroke="' in svg


def test_ac0835_l_committed_svg_is_below_review_threshold() -> None:
    record = review_variant(
        "AC0835_L",
        source="successful_conversion",
        svg_dirs=(Path("artifacts/regression_baseline/legacy_ac08/svgs"),),
    )

    assert record.status == "ok"
    assert record.width == 25
    assert record.height == 25
    assert record.mean_delta2 is not None
    assert record.mean_delta2 == pytest.approx(7629.90234375)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676


def test_ac0922_s_committed_snapshot_preserves_circle_connector_quality() -> None:
    record = _review_committed_snapshot("AC0922_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 25
    assert record.height == 15
    assert record.svg_path == (
        "artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0922_S.svg"
    )
    assert record.mean_delta2 == pytest.approx(
        _committed_mean_delta2("AC0922_S", 5359.11181640625)
    )
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<circle" in svg
    assert "<line" in svg


def test_ac0414_s_committed_svg_preserves_partitioned_circle_quality() -> None:
    record = _review_committed_snapshot("AC0414_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 20
    assert record.height == 20
    assert record.svg_path == "artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0414_S.svg"
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0414_S", 703.8825073242188))
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<svg" in svg
    assert svg.count("<path") >= 2


def test_ac0130_m_committed_svg_preserves_humidifier_geometry_and_quality() -> None:
    record = _review_committed_snapshot("AC0130_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 30
    assert record.height == 60
    assert record.svg_path == "artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0130_M.svg"
    # The historical JSON predates the committed SVG. Pin the independently
    # measured SVG value rather than comparing it with that stale metadata.
    assert record.mean_delta2 == pytest.approx(240.76388549804688)
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    # This snapshot was replaced by the registered humidifier assembly.
    root = ET.fromstring(svg)
    ns = {'svg': 'http://www.w3.org/2000/svg'}
    for group in ('background', 'left-rail', 'dashed-frame'):
        assert root.find(f'svg:g[@id="{group}"]/svg:rect', ns) is not None
    nozzles = root.findall('svg:g[@id="nozzles"]/svg:polygon', ns)
    assert {node.get('id') for node in nozzles} == {f'nozzle-{i}' for i in range(1, 6)}
    sprays = root.findall('svg:g[@id="spray-mists"]/svg:g', ns)
    assert {node.get('id') for node in sprays} == {f'spray-{i}' for i in range(1, 6)}
    assert all(len(node.findall('svg:line', ns)) == 3 for node in sprays)
    assert root.find('.//svg:image', ns) is None


def test_ac0130_committed_svg_preserves_full_size_cross_quality() -> None:
    record = _review_committed_snapshot("AC0130", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 40
    assert record.height == 80
    assert record.svg_path == "artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0130.svg"
    assert record.mean_delta2 == pytest.approx(1921.981201171875)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert '<g id="metal_gradient">' in svg
    assert '<rect id="main_rect"' in svg
    assert 'id="diagonal_1_tl_br"' in svg
    assert 'id="diagonal_2_tr_bl"' in svg
    assert 'id="minus_glyph_2"' in svg
    assert "<image" not in svg


def test_ac0551_2_m_committed_svg_preserves_chevron_quality() -> None:
    record = review_variant("AC0551_2_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 30
    assert record.height == 60
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0551_2_M", 3294.235595703125))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<svg" in svg
    assert 'stroke="' in svg


def test_ac0254_2_committed_svg_preserves_left_rotated_circular_damper_quality() -> None:
    record = _review_committed_snapshot("AC0254_2", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 31
    assert record.height == 31
    assert record.mean_delta2 <= _committed_mean_delta2("AC0254_2", 587.0509643554688)+1e-6
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="left_rotated_circular_damper_circle"' in svg
    assert 'id="left_rotated_circular_damper_blade"' in svg
    assert svg.count("<circle") == 1
    assert svg.count("<polygon") == 1
    assert "<image" not in svg


def test_ac0732_1_s_committed_svg_preserves_right_facing_p_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0732_1_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 25
    assert record.height == 15
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0732_1_S", 3659.34130859375))
    # Keep the original accepted quality bound independent of snapshot updates.
    assert record.mean_delta2 <= 3659.34130859375
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="right_facing_square_kelle_p_connector"' in svg
    assert 'id="right_facing_square_kelle_p_body"' in svg
    assert 'id="right_facing_square_kelle_p_label"' in svg
    assert ">P</text>" in svg
    assert "<ellipse" not in svg and "<circle" not in svg
    assert "<image" not in svg


def test_ac0732_1_l_committed_svg_preserves_right_facing_p_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0732_1_L", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 45
    assert record.height == 25
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0732_1_L", 6015.9892578125))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="right_facing_square_kelle_p_connector"' in svg
    assert 'id="right_facing_square_kelle_p_body"' in svg
    assert 'id="right_facing_square_kelle_p_label"' in svg
    assert "<image" not in svg


def test_ac0732_1_m_committed_svg_preserves_right_facing_p_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0732_1_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 35
    assert record.height == 20
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0732_1_M", 3317.628662109375))
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="right_facing_square_kelle_p_connector"' in svg
    assert 'id="right_facing_square_kelle_p_body"' in svg
    assert 'id="right_facing_square_kelle_p_label"' in svg
    assert ">P</text>" in svg
    assert "rotate(" in svg
    assert "<image" not in svg


def test_ac0733_1_l_committed_svg_preserves_horizontal_p_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0733_1_L", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 25
    assert record.height == 45
    assert record.mean_delta2 == pytest.approx(2707.703125)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="right_rotated_square_kelle_p_connector"' in svg
    assert 'id="right_rotated_square_kelle_p_body"' in svg
    assert 'id="right_rotated_square_kelle_p_label"' in svg
    assert ">P</text>" in svg
    assert "rotate(" not in svg
    assert "<image" not in svg


def test_ac0733_1_m_committed_svg_preserves_horizontal_p_kelle_quality() -> None:
    record = review_variant("AC0733_1_M", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 20
    assert record.height == 35
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0733_1_M", 3555.33154296875))
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="right_rotated_square_kelle_p_connector"' in svg
    assert 'id="right_rotated_square_kelle_p_body"' in svg
    assert 'id="right_rotated_square_kelle_p_label"' in svg
    assert ">P</text>" in svg
    assert "rotate(" in svg
    assert "<image" not in svg


def test_ac0722_1_l_committed_svg_preserves_horizontal_t_kelle_quality() -> None:
    record = review_variant("AC0722_1_L", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 45
    assert record.height == 25
    assert record.mean_delta2 == pytest.approx(2764.055908203125)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="left_rotated_square_kelle_t_connector"' in svg
    assert 'id="left_rotated_square_kelle_t_body"' in svg
    assert 'id="left_rotated_square_kelle_t_label"' in svg
    assert ">T</text>" in svg
    assert "rotate(" not in svg
    assert "<image" not in svg


def test_ac0722_1_s_committed_svg_preserves_small_horizontal_t_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0722_1_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 25
    assert record.height == 15
    assert record.mean_delta2 == pytest.approx(2729.645263671875)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="left_rotated_square_kelle_t_connector"' in svg
    assert 'id="left_rotated_square_kelle_t_body"' in svg
    assert 'id="left_rotated_square_kelle_t_label"' in svg
    assert ">T</text>" in svg
    assert "rotate(" not in svg
    assert "<image" not in svg


def test_ac0723_1_s_committed_svg_preserves_vertical_square_t_kelle_quality() -> None:
    record = review_variant("AC0723_1_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 15
    assert record.height == 25
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0723_1_S", 2197.709228515625))
    _assert_normalized_mse_matches_mean_delta2(record)

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<path" in svg
    assert "<image" not in svg


def test_ac0701_1_s_committed_svg_preserves_upright_square_kelle_quality() -> None:
    record = _review_committed_snapshot("AC0701_1_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 15
    assert record.height == 25
    assert record.mean_delta2 == pytest.approx(425.97601318359375)
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert 'id="upright_square_kelle_connector"' in svg
    assert 'id="upright_square_kelle_body"' in svg
    assert svg.count("<rect") == 1
    assert svg.count("<path") == 1
    assert "<text" not in svg
    assert "rotate(" not in svg
    assert "<image" not in svg


def test_ac0845_s_committed_svg_preserves_connector_free_rh_badge_quality() -> None:
    record = _review_committed_snapshot("AC0845_S", source="diff_inventory")

    assert record.status == "ok"
    assert record.width == 15
    assert record.height == 15
    assert record.mean_delta2 == pytest.approx(_committed_mean_delta2("AC0845_S", 6536.853515625))
    assert record.normalized_mse is not None
    assert record.normalized_mse < 0.045945679012345676

    svg = Path(record.svg_path).read_text(encoding="utf-8")
    assert "<circle" in svg
    assert "<path" in svg
    assert "<line" not in svg
    assert "<image" not in svg
