#!/usr/bin/env bash
set -euo pipefail

SUMMARY_PATH="artifacts/converted_images/reports/chain_phase_telemetry_summary.txt"
REPORTS_DIR="artifacts/converted_images/reports"
REQUIRE_DRIFT_SUMMARY=0
REQUIRE_REPORT_CONSISTENCY=0
SKIP_PYTEST=0
PYTHON_BIN="${PYTHON:-python}"

usage() {
  cat <<'USAGE'
Usage: tools/run_local_completion_checks.sh [--summary PATH] [--require-drift-summary]
       [--reports-dir PATH] [--require-report-consistency] [--skip-pytest]

Runs the standard local completion profile:
  1. image-ID hardcoding ratchet
  2. syntax/import compilation for src and tests
  3. the pytest suite
  4. the ImageConverter CLI help smoke test
  5. the report-consistency gate when conversion reports are present
  6. the chain-telemetry drift gate when a summary artifact is present

The --skip-pytest option is for CI jobs that depend on the complete pytest matrix.
The active Python environment supplies runtime dependencies. Compatible bundled
packages are fallbacks managed by the application. By default both report gates
are advisory: historical or partial checked-in artifacts must not fail a
code-only completion profile. Use --require-report-consistency or
--require-drift-summary to make the respective gate fatal.
USAGE
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --summary)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: --summary requires a path" >&2
        usage >&2
        exit 2
      fi
      SUMMARY_PATH="$2"
      shift 2
      ;;
    --skip-pytest)
      SKIP_PYTEST=1
      shift
      ;;
    --require-drift-summary)
      REQUIRE_DRIFT_SUMMARY=1
      shift
      ;;
    --reports-dir)
      if [[ $# -lt 2 ]]; then
        echo "ERROR: --reports-dir requires a path" >&2
        usage >&2
        exit 2
      fi
      REPORTS_DIR="$2"
      shift 2
      ;;
    --require-report-consistency)
      REQUIRE_REPORT_CONSISTENCY=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

run_step() {
  local label="$1"
  shift
  echo "==> ${label}"
  "$@"
}

run_step "image-ID hardcoding ratchet" "$PYTHON_BIN" tools/check_no_new_image_id_hardcoding.py
run_step "compileall" "$PYTHON_BIN" -m compileall src tests
if [[ "$SKIP_PYTEST" -eq 0 ]]; then
  run_step "pytest" "$PYTHON_BIN" -m pytest
else
  echo "==> pytest already verified by the prerequisite CI matrix"
fi
run_step "ImageConverter CLI help" "$PYTHON_BIN" -m src.imageCompositeConverter --help

if [[ -f "$REPORTS_DIR/conversion_checkpoint.json" ]]; then
  echo "==> report consistency gate"
  set +e
  "$PYTHON_BIN" tools/check_report_consistency.py "$REPORTS_DIR"
  REPORT_STATUS=$?
  set -e
  if [[ "$REPORT_STATUS" -ne 0 ]]; then
    if [[ "$REQUIRE_REPORT_CONSISTENCY" -eq 1 ]]; then
      exit "$REPORT_STATUS"
    fi
    echo "WARN: advisory report consistency gate failed for ${REPORTS_DIR}; use --require-report-consistency to make this fatal."
  fi
else
  echo "==> report consistency gate"
  echo "SKIP: conversion checkpoint is missing: ${REPORTS_DIR}/conversion_checkpoint.json"
fi

if [[ -f "$SUMMARY_PATH" ]]; then
  echo "==> chain telemetry drift gate"
  set +e
  "$PYTHON_BIN" tools/check_chain_telemetry_drift_gate.py "$SUMMARY_PATH"
  DRIFT_STATUS=$?
  set -e
  if [[ "$DRIFT_STATUS" -ne 0 ]]; then
    if [[ "$REQUIRE_DRIFT_SUMMARY" -eq 1 ]]; then
      exit "$DRIFT_STATUS"
    fi
    echo "WARN: advisory drift gate failed for ${SUMMARY_PATH}; use --require-drift-summary to make this fatal."
  fi
elif [[ "$REQUIRE_DRIFT_SUMMARY" -eq 1 ]]; then
  echo "ERROR: required drift summary artifact is missing: ${SUMMARY_PATH}" >&2
  exit 1
else
  echo "==> chain telemetry drift gate"
  echo "SKIP: drift summary artifact is missing: ${SUMMARY_PATH}"
fi
