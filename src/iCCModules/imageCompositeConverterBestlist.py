"""Best-list helpers for all converted image variants."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from .imageCompositeConverterBatchRunState import atomicTextFileImpl


BESTLIST_COLUMNS = (
    "variant",
    "filename",
    "status",
    "best_iter",
    "best_error",
    "error_per_pixel",
    "mean_delta2",
    "std_delta2",
)


def conversionBestlistManifestPathImpl(reports_out_dir: str) -> Path:
    return Path(reports_out_dir) / "conversion_bestlist.csv"


def conversionBestlistSnapshotDirImpl(reports_out_dir: str) -> Path:
    return Path(reports_out_dir) / "conversion_bestlist_snapshots"


def conversionBestlistSnapshotPathsImpl(reports_out_dir: str, variant: str) -> dict[str, Path]:
    base = conversionBestlistSnapshotDirImpl(reports_out_dir)
    base.mkdir(parents=True, exist_ok=True)
    return {
        "svg": base / f"{variant}.svg",
        "log": base / f"{variant}_element_validation.log",
        "row": base / f"{variant}.json",
    }


def _as_float(value: object) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("inf")


def readConversionBestlistMetricsImpl(manifest_path: Path) -> dict[str, dict[str, object]]:
    if not manifest_path.exists():
        return {}

    rows: dict[str, dict[str, object]] = {}
    with manifest_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for raw in reader:
            variant = str(raw.get("variant", "")).strip().upper()
            if not variant:
                continue
            row: dict[str, object] = {
                "variant": variant,
                "filename": str(raw.get("filename", "")).strip(),
                "status": str(raw.get("status", "")).strip(),
                "best_iter": int(float(raw.get("best_iter", 0) or 0)),
                "best_error": _as_float(raw.get("best_error", "")),
                "error_per_pixel": _as_float(raw.get("error_per_pixel", "")),
                "mean_delta2": _as_float(raw.get("mean_delta2", "")),
                "std_delta2": _as_float(raw.get("std_delta2", "")),
            }
            rows[variant] = row
    return rows


def _runtime_variant_stem(variant: str, row: dict[str, object] | None = None) -> str:
    if isinstance(row, dict):
        filename = str(row.get("filename", "")).strip()
        if filename:
            return Path(filename).stem
    normalized = str(variant).strip()
    if normalized.upper().endswith("_SIA"):
        return f"{normalized[:-4]}_sia"
    return normalized


def pruneConversionBestlistRowsWithoutSvgImpl(
    rows: dict[str, dict[str, object]],
    svg_out_dir: str,
) -> dict[str, dict[str, object]]:
    svg_dir = Path(svg_out_dir)
    if not rows:
        return {}

    pruned: dict[str, dict[str, object]] = {}
    for variant, row in rows.items():
        normalized_variant = str(variant).strip().upper()
        if not normalized_variant:
            continue
        runtime_stem = _runtime_variant_stem(normalized_variant, row)
        if (svg_dir / f"{runtime_stem}.svg").exists():
            pruned[normalized_variant] = row
    return pruned


def writeConversionBestlistMetricsImpl(manifest_path: Path, rows: dict[str, dict[str, object]]) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with atomicTextFileImpl(manifest_path, newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(BESTLIST_COLUMNS)
        for variant in sorted(rows):
            row = rows[variant]
            writer.writerow(
                [
                    variant,
                    str(row.get("filename", "")).strip(),
                    str(row.get("status", "")).strip(),
                    int(float(row.get("best_iter", 0) or 0)),
                    "" if not math.isfinite(_as_float(row.get("best_error"))) else f"{_as_float(row.get('best_error')):.6f}",
                    "" if not math.isfinite(_as_float(row.get("error_per_pixel"))) else f"{_as_float(row.get('error_per_pixel')):.8f}",
                    "" if not math.isfinite(_as_float(row.get("mean_delta2"))) else f"{_as_float(row.get('mean_delta2')):.6f}",
                    "" if not math.isfinite(_as_float(row.get("std_delta2"))) else f"{_as_float(row.get('std_delta2')):.6f}",
                ]
            )


def mergeConversionReportRowsImpl(
    previous_rows: dict[str, dict[str, object]],
    current_rows: dict[str, dict[str, object]],
) -> dict[str, dict[str, object]]:
    """Accumulate report evidence without using old rows for conversion decisions."""
    return {**previous_rows, **current_rows}


def storeConversionBestlistSnapshotImpl(
    variant: str,
    row: dict[str, object],
    svg_out_dir: str,
    reports_out_dir: str,
) -> None:
    paths = conversionBestlistSnapshotPathsImpl(reports_out_dir, variant)
    runtime_stem = _runtime_variant_stem(variant, row)
    svg_path = Path(svg_out_dir) / f"{runtime_stem}.svg"
    if svg_path.exists():
        paths["svg"].write_text(svg_path.read_text(encoding="utf-8"), encoding="utf-8")

    log_path = Path(reports_out_dir) / f"{runtime_stem}_element_validation.log"
    if log_path.exists():
        paths["log"].write_text(log_path.read_text(encoding="utf-8"), encoding="utf-8")

    paths["row"].write_text(json.dumps(row, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def restoreConversionBestlistSnapshotImpl(
    variant: str,
    svg_out_dir: str,
    reports_out_dir: str,
) -> dict[str, object] | None:
    paths = conversionBestlistSnapshotPathsImpl(reports_out_dir, variant)
    restored = False
    payload = None
    if paths['row'].exists():
        try:
            payload = json.loads(paths['row'].read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            pass
    runtime_stem = _runtime_variant_stem(variant, payload)
    svg_path = Path(svg_out_dir) / f"{runtime_stem}.svg"
    if paths["svg"].exists():
        svg_path.parent.mkdir(parents=True, exist_ok=True)
        svg_path.write_text(paths["svg"].read_text(encoding="utf-8"), encoding="utf-8")
        restored = True

    log_path = Path(reports_out_dir) / f"{runtime_stem}_element_validation.log"
    if paths["log"].exists():
        log_path.write_text(paths["log"].read_text(encoding="utf-8"), encoding="utf-8")
        restored = True

    return payload if restored and isinstance(payload, dict) else None


def isConversionBestlistCandidateBetterImpl(
    previous_row: dict[str, object] | None,
    candidate_row: dict[str, object],
    evaluate_candidate_fn,
) -> bool:
    if previous_row is None:
        return True

    # A semantic status or spatial score cannot override a higher pixel mean.
    previous_mean = _as_float(previous_row.get('mean_delta2'))
    if not math.isfinite(previous_mean) or not _as_float(candidate_row.get('mean_delta2')) <= previous_mean:
        return False

    prev_status = str(previous_row.get("status", "")).strip().lower()
    cand_status = str(candidate_row.get("status", "")).strip().lower()
    if prev_status in {"semantic_ok", "validated"} and cand_status not in {"semantic_ok", "validated"}:
        return False
    if prev_status not in {"semantic_ok", "validated"} and cand_status in {"semantic_ok", "validated"}:
        return True

    def _has_ac0223_valve_head(row: dict[str, object] | None) -> bool:
        if not isinstance(row, dict):
            return False
        params = row.get("params")
        if not isinstance(params, dict):
            return False
        return str(params.get("head_style", "")).lower() == "ac0223_triple_valve"

    if _has_ac0223_valve_head(candidate_row) and not _has_ac0223_valve_head(previous_row):
        # Three-way valve badges without the valve head are semantically wrong,
        # even when the raw pixel error happens to be lower.
        return True

    improved, *_ = evaluate_candidate_fn(previous_row, candidate_row)
    return bool(improved)


def isConversionBestlistCandidateAtLeastAsGoodImpl(
    previous_row: dict[str, object] | None,
    candidate_row: dict[str, object],
) -> bool:
    """Return whether a candidate may be emitted without regressing the best-list.

    Unlike :func:`isConversionBestlistCandidateBetterImpl`, equality is accepted
    here.  This is used as a final guard for explicit review/conversion tasks:
    every selected output must be at least as good as the previously accepted
    best-list snapshot, otherwise the snapshot is restored.
    """

    if previous_row is None:
        return True

    # A semantic status or spatial score cannot override a higher pixel mean.
    previous_mean = _as_float(previous_row.get('mean_delta2'))
    if not math.isfinite(previous_mean) or not _as_float(candidate_row.get('mean_delta2')) <= previous_mean:
        return False

    prev_status = str(previous_row.get("status", "")).strip().lower()
    cand_status = str(candidate_row.get("status", "")).strip().lower()
    if prev_status in {"semantic_ok", "validated"} and cand_status not in {"semantic_ok", "validated"}:
        return False
    if prev_status not in {"semantic_ok", "validated"} and cand_status in {"semantic_ok", "validated"}:
        return True

    def _has_ac0223_valve_head(row: dict[str, object] | None) -> bool:
        if not isinstance(row, dict):
            return False
        params = row.get("params")
        if not isinstance(params, dict):
            return False
        return str(params.get("head_style", "")).lower() == "ac0223_triple_valve"

    if _has_ac0223_valve_head(candidate_row) and not _has_ac0223_valve_head(previous_row):
        return True

    tolerance = 1e-9
    prev_spatial = _as_float(previous_row.get("spatial_quality_score"))
    cand_spatial = _as_float(candidate_row.get("spatial_quality_score"))
    if math.isfinite(prev_spatial) and math.isfinite(cand_spatial):
        return cand_spatial <= prev_spatial + max(tolerance, abs(prev_spatial) * tolerance)

    for key in ("error_per_pixel", "mean_delta2"):
        previous_value = _as_float(previous_row.get(key))
        candidate_value = _as_float(candidate_row.get(key))
        if not math.isfinite(previous_value):
            continue
        if not math.isfinite(candidate_value):
            return False
        if candidate_value > previous_value + max(tolerance, abs(previous_value) * tolerance):
            return False
    return True


def chooseConversionBestlistRowImpl(
    candidate_row: dict[str, object],
    previous_row: dict[str, object] | None,
    restored_row: dict[str, object] | None,
) -> dict[str, object]:
    if previous_row is None:
        return dict(candidate_row)

    selected_row = dict(candidate_row)
    for key in ("best_iter", "best_error", "error_per_pixel", "mean_delta2", "std_delta2", "status"):
        if key in previous_row:
            selected_row[key] = previous_row[key]
    if isinstance(restored_row, dict):
        for key in ("best_iter", "best_error", "error_per_pixel", "mean_delta2", "std_delta2", "status"):
            if key in restored_row:
                selected_row[key] = restored_row[key]
    return selected_row


def repairAc0223BestlistArtifactsImpl(output_root: str) -> dict[str, object]:
    """Remove stale three-way valve bestlist artifacts that miss head semantics."""
    root = Path(output_root)
    svg_out_dir = root / "converted_svgs"
    reports_out_dir = root / "reports"
    manifest_path = conversionBestlistManifestPathImpl(str(reports_out_dir))

    rows = readConversionBestlistMetricsImpl(manifest_path)
    targets = ("AC0223_L", "AC0223_M", "AC0223_S")
    removed_variants: list[str] = []

    for variant in targets:
        snapshot_paths = conversionBestlistSnapshotPathsImpl(str(reports_out_dir), variant)
        has_any_artifact = (
            variant in rows
            or snapshot_paths["svg"].exists()
            or snapshot_paths["log"].exists()
            or snapshot_paths["row"].exists()
            or (svg_out_dir / f"{variant}.svg").exists()
            or (reports_out_dir / f"{variant}_element_validation.log").exists()
            or (root / "diff_pngs" / f"{variant}_diff.png").exists()
        )
        if not has_any_artifact:
            continue

        snapshot_row = None
        try:
            if snapshot_paths["row"].exists():
                payload = json.loads(snapshot_paths["row"].read_text(encoding="utf-8"))
                if isinstance(payload, dict):
                    snapshot_row = payload
        except (OSError, json.JSONDecodeError):
            snapshot_row = None

        params = snapshot_row.get("params") if isinstance(snapshot_row, dict) else None
        has_valve_head = isinstance(params, dict) and str(params.get("head_style", "")).lower() == "ac0223_triple_valve"
        if has_valve_head:
            continue

        removed_variants.append(variant)
        rows.pop(variant, None)

        runtime_svg = svg_out_dir / f"{variant}.svg"
        runtime_log = reports_out_dir / f"{variant}_element_validation.log"
        runtime_diff = root / "diff_pngs" / f"{variant}_diff.png"
        for path in (
            snapshot_paths["svg"],
            snapshot_paths["log"],
            snapshot_paths["row"],
            runtime_svg,
            runtime_log,
            runtime_diff,
        ):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                # Keep repair resilient in partially locked local workdirs.
                pass

    if removed_variants:
        writeConversionBestlistMetricsImpl(manifest_path, rows)

    return {
        "output_root": str(root),
        "checked_variants": list(targets),
        "removed_variants": removed_variants,
        "removed_count": len(removed_variants),
    }
