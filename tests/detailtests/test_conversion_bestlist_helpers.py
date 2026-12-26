from __future__ import annotations

from pathlib import Path
import pytest

from src.iCCModules import imageCompositeConverterBestlist as bestlist_helpers


def test_report_row_merge_preserves_previous_variants_and_prefers_current_rows() -> None:
    previous = {
        "FIRST": {"variant": "FIRST", "best_error": 4.0},
        "REBUILT": {"variant": "REBUILT", "best_error": 3.0},
    }
    current = {
        "REBUILT": {"variant": "REBUILT", "best_error": 2.0},
        "LAST": {"variant": "LAST", "best_error": 1.0},
    }

    merged = bestlist_helpers.mergeConversionReportRowsImpl(previous, current)

    assert set(merged) == {"FIRST", "REBUILT", "LAST"}
    assert merged["REBUILT"]["best_error"] == 2.0


def test_candidate_better_when_no_previous() -> None:
    assert bestlist_helpers.isConversionBestlistCandidateBetterImpl(
        previous_row=None,
        candidate_row={"status": "composite_ok", "error_per_pixel": 0.2, "mean_delta2": 1.0},
        evaluate_candidate_fn=lambda _a, _b: (False, "", 0.0, 0.0, 0.0, 0.0),
    )


def test_candidate_rejects_semantic_ok_with_higher_mean_error() -> None:
    better = bestlist_helpers.isConversionBestlistCandidateBetterImpl(
        previous_row={"status": "semantic_mismatch", "error_per_pixel": 0.1, "mean_delta2": 1.0},
        candidate_row={"status": "semantic_ok", "error_per_pixel": 0.3, "mean_delta2": 4.0},
        evaluate_candidate_fn=lambda _a, _b: (False, "", 0.0, 0.0, 0.0, 0.0),
    )
    assert better is False


def test_candidate_prefers_ac0223_with_valve_head_metadata() -> None:
    better = bestlist_helpers.isConversionBestlistCandidateBetterImpl(
        previous_row={
            "base": "AC0223",
            "status": "semantic_ok",
            "params": {"arm_enabled": True},
            "error_per_pixel": 0.02,
            "mean_delta2": 1.0,
        },
        candidate_row={
            "base": "AC0223",
            "status": "semantic_ok",
            "params": {"head_style": "ac0223_triple_valve", "arm_enabled": True},
            "error_per_pixel": 0.03,
            "mean_delta2": 1.0,
        },
        evaluate_candidate_fn=lambda _a, _b: (False, "", 0.0, 0.0, 0.0, 0.0),
    )
    assert better is True


def test_candidate_prefers_neutral_valve_head_metadata_without_catalog_base() -> None:
    better = bestlist_helpers.isConversionBestlistCandidateBetterImpl(
        previous_row={
            "base": "ZZ_NEUTRAL_VALVE",
            "status": "semantic_ok",
            "params": {"arm_enabled": True},
            "error_per_pixel": 0.02,
            "mean_delta2": 1.0,
        },
        candidate_row={
            "base": "ZZ_NEUTRAL_VALVE",
            "status": "semantic_ok",
            "params": {"head_style": "ac0223_triple_valve", "arm_enabled": True},
            "error_per_pixel": 0.03,
            "mean_delta2": 1.0,
        },
        evaluate_candidate_fn=lambda _a, _b: (False, "", 0.0, 0.0, 0.0, 0.0),
    )
    assert better is True


def test_candidate_at_least_as_good_allows_equal_bestlist_quality() -> None:
    previous = {"status": "semantic_ok", "error_per_pixel": 0.2, "mean_delta2": 1.5}
    candidate = {"status": "semantic_ok", "error_per_pixel": 0.2, "mean_delta2": 1.5}

    assert bestlist_helpers.isConversionBestlistCandidateAtLeastAsGoodImpl(previous, candidate) is True


def test_candidate_at_least_as_good_rejects_pixel_regression() -> None:
    previous = {"status": "semantic_ok", "error_per_pixel": 0.2, "mean_delta2": 1.5}
    candidate = {"status": "semantic_ok", "error_per_pixel": 0.21, "mean_delta2": 1.5}

    assert bestlist_helpers.isConversionBestlistCandidateAtLeastAsGoodImpl(previous, candidate) is False


def test_candidate_at_least_as_good_rejects_semantic_regression() -> None:
    previous = {"status": "semantic_ok", "error_per_pixel": 0.2, "mean_delta2": 1.5}
    candidate = {"status": "semantic_mismatch", "error_per_pixel": 0.1, "mean_delta2": 1.0}

    assert bestlist_helpers.isConversionBestlistCandidateAtLeastAsGoodImpl(previous, candidate) is False


def test_bestlist_manifest_read_write_roundtrip(tmp_path: Path) -> None:
    manifest = tmp_path / "conversion_bestlist.csv"
    rows = {
        "AC0800_S": {
            "variant": "AC0800_S",
            "filename": "AC0800_S.jpg",
            "status": "semantic_ok",
            "best_iter": 4,
            "best_error": 123.5,
            "error_per_pixel": 0.11111111,
            "mean_delta2": 1.5,
            "std_delta2": 0.2,
        }
    }

    bestlist_helpers.writeConversionBestlistMetricsImpl(manifest, rows)
    loaded = bestlist_helpers.readConversionBestlistMetricsImpl(manifest)

    assert loaded["AC0800_S"]["status"] == "semantic_ok"
    assert float(loaded["AC0800_S"]["mean_delta2"]) == 1.5


def test_store_and_restore_bestlist_snapshot_roundtrip(tmp_path: Path) -> None:
    svg_out = tmp_path / "svg"
    reports = tmp_path / "reports"
    svg_out.mkdir()
    reports.mkdir()
    variant = "AC0800_S"

    (svg_out / f"{variant}.svg").write_text("<svg>best</svg>", encoding="utf-8")
    (reports / f"{variant}_element_validation.log").write_text("status=semantic_ok", encoding="utf-8")

    bestlist_helpers.storeConversionBestlistSnapshotImpl(
        variant=variant,
        row={"variant": variant, "status": "semantic_ok", "best_error": 1.23},
        svg_out_dir=str(svg_out),
        reports_out_dir=str(reports),
    )

    (svg_out / f"{variant}.svg").write_text("<svg>worse</svg>", encoding="utf-8")
    restored = bestlist_helpers.restoreConversionBestlistSnapshotImpl(
        variant=variant,
        svg_out_dir=str(svg_out),
        reports_out_dir=str(reports),
    )

    assert (svg_out / f"{variant}.svg").read_text(encoding="utf-8") == "<svg>best</svg>"
    assert isinstance(restored, dict)
    assert restored.get("status") == "semantic_ok"


def test_prune_bestlist_rows_without_existing_svg(tmp_path: Path) -> None:
    svg_out = tmp_path / "svg"
    svg_out.mkdir()
    (svg_out / "AC0800_S.svg").write_text("<svg/>", encoding="utf-8")

    rows = {
        "AC0800_S": {"variant": "AC0800_S", "filename": "AC0800_S.jpg"},
        "AC0834_S": {"variant": "AC0834_S", "filename": "AC0834_S.jpg"},
    }

    pruned = bestlist_helpers.pruneConversionBestlistRowsWithoutSvgImpl(rows, str(svg_out))

    assert list(pruned) == ["AC0800_S"]


def test_choose_conversion_bestlist_row_prefers_previous_and_restored_values() -> None:
    selected = bestlist_helpers.chooseConversionBestlistRowImpl(
        candidate_row={
            "variant": "AC0800_S",
            "best_iter": 7,
            "best_error": 10.0,
            "error_per_pixel": 0.1,
            "mean_delta2": 2.0,
            "std_delta2": 0.5,
            "status": "semantic_mismatch",
        },
        previous_row={
            "best_iter": 3,
            "best_error": 5.0,
            "error_per_pixel": 0.05,
            "status": "semantic_ok",
        },
        restored_row={
            "best_error": 4.0,
            "mean_delta2": 1.1,
        },
    )

    assert selected["best_iter"] == 3
    assert selected["best_error"] == 4.0
    assert selected["error_per_pixel"] == 0.05
    assert selected["mean_delta2"] == 1.1
    assert selected["status"] == "semantic_ok"


def test_repair_ac0223_bestlist_artifacts_removes_stale_snapshots(tmp_path: Path) -> None:
    out_root = tmp_path / "converted"
    reports = out_root / "reports"
    snap = reports / "conversion_bestlist_snapshots"
    svg_dir = out_root / "converted_svgs"
    diff_dir = out_root / "diff_pngs"
    for path in (reports, snap, svg_dir, diff_dir):
        path.mkdir(parents=True, exist_ok=True)

    bestlist = reports / "conversion_bestlist.csv"
    bestlist.write_text(
        "\n".join(
            [
                "variant;filename;status;best_iter;best_error;error_per_pixel;mean_delta2;std_delta2",
                "AC0223_L;AC0223_L.jpg;semantic_ok;1;10.0;0.01;1.0;0.2",
                "AC0223_M;AC0223_M.jpg;semantic_ok;1;11.0;0.02;1.1;0.3",
            ]
        ),
        encoding="utf-8",
    )

    (snap / "AC0223_L.json").write_text('{"params":{"arm_enabled":true}}', encoding="utf-8")
    (snap / "AC0223_M.json").write_text('{"params":{"head_style":"ac0223_triple_valve"}}', encoding="utf-8")
    for variant in ("AC0223_L", "AC0223_M"):
        (snap / f"{variant}.svg").write_text("<svg/>", encoding="utf-8")
        (snap / f"{variant}_element_validation.log").write_text("status=semantic_ok", encoding="utf-8")
        (svg_dir / f"{variant}.svg").write_text("<svg/>", encoding="utf-8")
        (reports / f"{variant}_element_validation.log").write_text("status=semantic_ok", encoding="utf-8")
        (diff_dir / f"{variant}_diff.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    result = bestlist_helpers.repairAc0223BestlistArtifactsImpl(str(out_root))

    assert result["removed_count"] == 1
    assert result["removed_variants"] == ["AC0223_L"]
    assert not (snap / "AC0223_L.json").exists()
    assert (snap / "AC0223_M.json").exists()
    manifest = bestlist.read_text(encoding="utf-8")
    assert "AC0223_L;" not in manifest
    assert "AC0223_M;" in manifest


@pytest.mark.parametrize('variant,runtime_stem', [
    ('AC0224_M_SIA', 'AC0224_M_sia'), ('PROBE_01', 'probe_01'), ('MIXEDCASE', 'MixedCase')])
def test_store_and_restore_snapshot_uses_runtime_filename_casing(tmp_path: Path, variant, runtime_stem) -> None:
    svg_out = tmp_path / "svg"
    reports = tmp_path / "reports"
    svg_out.mkdir()
    reports.mkdir()
    row = {"variant": variant, "filename": f"{runtime_stem}.jpg", "status": "converted"}

    (svg_out / f"{runtime_stem}.svg").write_text("<svg>crossed-square</svg>", encoding="utf-8")
    (reports / f"{runtime_stem}_element_validation.log").write_text(
        "geometry_ir_handle_shape_1=crossed_square", encoding="utf-8"
    )

    bestlist_helpers.storeConversionBestlistSnapshotImpl(
        variant=variant,
        row=row,
        svg_out_dir=str(svg_out),
        reports_out_dir=str(reports),
    )
    (svg_out / f"{runtime_stem}.svg").write_text("<svg>circle</svg>", encoding="utf-8")

    restored = bestlist_helpers.restoreConversionBestlistSnapshotImpl(
        variant=variant,
        svg_out_dir=str(svg_out),
        reports_out_dir=str(reports),
    )

    assert (svg_out / f"{runtime_stem}.svg").read_text(encoding="utf-8") == "<svg>crossed-square</svg>"
    assert len(list(svg_out.glob('*.svg'))) == 1
    assert restored == row
