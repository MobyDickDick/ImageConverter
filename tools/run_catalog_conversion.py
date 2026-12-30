#!/usr/bin/env python3
"""Run a resumable, sharded full-catalog conversion with a timeout per image."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SUPPORTED_SUFFIXES = {".bmp", ".jpeg", ".jpg", ".png"}
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
from tools.deferred_flame_tests import partition_flame_cases


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=Path("artifacts/images_to_convert"))
    parser.add_argument(
        "--descriptions-path",
        type=Path,
        default=Path("artifacts/images_to_convert/Finale_Wurzelformen_V3.xml"),
    )
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/catalog-conversion"))
    parser.add_argument("--timeout-seconds", type=float, default=60.0)
    parser.add_argument('--adaptive-max-seconds',type=float,
        help='Optionales hartes Maximum für eine fortschrittsabhängige Verlängerung über --timeout-seconds hinaus')
    parser.add_argument("--iterations", type=int, default=64)
    parser.add_argument("--shard-index", type=int, default=0)
    parser.add_argument("--shard-count", type=int, default=1)
    parser.add_argument("--resume", action=argparse.BooleanOptionalAction, default=True)
    return parser.parse_args()


def reserved_inputs(root: Path) -> tuple[set[str], set[str]]:
    """Respect sealed evaluation inputs before launching any converter.

    Baseline reserves are prospective, not proof of pristine historical inputs.
    Name and byte identity prevent a renamed copy from reopening a reservation.
    Malformed reservations fail closed rather than silently exposing the pool.
    """
    names, hashes = set(), set()
    for path in sorted((root/'config').glob('real_composition_holdout*.json')):
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('evaluation_policy', {}).get('status') == 'sealed_unrun':
            for case in data['cases']:
                names.update(Path(n).name.casefold() for n in [case['file'], *case.get('family_members', [])])
                if case.get('source_sha256'):
                    hashes.add(case['source_sha256'])
                hashes.update(case.get('source_sha256_by_file', {}).values())
    baseline = root/'artifacts/evaluation/conversion_baseline_v1/manifest.json'
    if baseline.is_file():
        data = json.loads(baseline.read_text(encoding='utf-8'))
        if data.get('schema') != 'conversion-baseline-v1' or not data.get('families'):
            raise ValueError('Invalid baseline reservation manifest')
        for family in data['families']:
            if family['split'] == 'reserved':
                if family['converter_trials'] != 0 or not family['members']:
                    raise ValueError('Reserved family must remain sealed and nonempty')
                for member in family['members']:
                    names.add(Path(member['path']).name.casefold())
                    hashes.add(member['sha256'])
    return names, hashes


def selected_images(input_dir: Path, shard_index: int, shard_count: int) -> list[Path]:
    images = sorted(
        path
        for path in input_dir.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES
    )
    names, hashes = reserved_inputs(PROJECT_ROOT)
    selected = []
    for index, path in enumerate(images):
        if index % shard_count != shard_index:
            continue  # Preserve existing shard assignment before exclusions.
        if (path.name.casefold() in names or
                (hashes and hashlib.sha256(path.read_bytes()).hexdigest() in hashes)):
            print(f'[CATALOG] reserved; not converted: {path.name}', flush=True)
            continue
        selected.append(path)
    return selected


def completed_variants(report_path: Path) -> set[str]:
    if not report_path.exists():
        return set()
    with report_path.open(encoding="utf-8", newline="") as handle:
        return {
            row["variant"]
            for row in csv.DictReader(handle)
            if row.get("variant") and row.get("status") == "completed" and row.get("returncode") == "0"
        }


def report_failure(variant: str, status: str, returncode: int) -> None:
    message = f"{variant}: {status} (return code {returncode})"
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::error title=Catalog conversion failed::{message}", flush=True)
    print(f"[CATALOG] ERROR: {message}", file=sys.stderr, flush=True)


def conversion_environment() -> dict[str, str]:
    env = os.environ.copy()
    # Each image is already supervised, but a native render crash must not
    # destroy its converter. Reuse bounded child processes to keep optimization
    # probes affordable; honor explicitly configured renderer modes.
    env.setdefault('IMAGE_CONVERTER_ISOLATE_SVG_RENDER', '1')
    env.setdefault('IMAGE_CONVERTER_REUSE_RENDER_WORKER', '1')
    py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
    vendor_site_packages = PROJECT_ROOT / "vendor" / f"linux-{py_tag}" / "site-packages"
    if vendor_site_packages.is_dir():
        existing_pythonpath = env.get("PYTHONPATH")
        pythonpath = [str(vendor_site_packages)]
        if existing_pythonpath:
            pythonpath.append(existing_pythonpath)
        env["PYTHONPATH"] = os.pathsep.join(pythonpath)
    return env


def main() -> int:
    args = parse_args()
    if args.shard_count < 1 or not 0 <= args.shard_index < args.shard_count:
        raise SystemExit("--shard-index must be between 0 and --shard-count - 1")
    if not math.isfinite(args.timeout_seconds) or args.timeout_seconds <= 0:
        raise SystemExit("--timeout-seconds must be greater than zero")
    maximum = args.timeout_seconds if args.adaptive_max_seconds is None else args.adaptive_max_seconds
    if not math.isfinite(maximum) or maximum < args.timeout_seconds:
        raise SystemExit('--adaptive-max-seconds must be finite and at least --timeout-seconds')

    shard_dir = args.output_dir / f"shard-{args.shard_index:02d}-of-{args.shard_count:02d}"
    report_path = shard_dir / "catalog_results.csv"
    shard_dir.mkdir(parents=True, exist_ok=True)
    done = completed_variants(report_path) if args.resume else set()
    images = selected_images(args.input_dir, args.shard_index, args.shard_count)
    descriptions = loadDescriptionMappingImpl(str(args.descriptions_path),
                                              get_base_name_from_file_fn=getBaseNameFromFileImpl)
    described = [dict(path=path, variant=path.stem, description=descriptions.get(path.name,
        descriptions.get(path.stem, descriptions.get(getBaseNameFromFileImpl(path.name), ''))))
        for path in images]
    active, deferred = partition_flame_cases(described)
    images = [case['path'] for case in active]
    (shard_dir/'deferred_cases.json').write_text(json.dumps(
        dict(deferred_count=len(deferred), deferred_cases=deferred), ensure_ascii=False, indent=2)+'\n',
        encoding='utf-8')
    for case in deferred:
        print(f"[CATALOG] deferred; not converted: {case['variant']}: {case['reason']}", flush=True)
    pending = [path for path in images if path.stem not in done]
    print(
        f"[CATALOG] shard={args.shard_index}/{args.shard_count} "
        f"selected={len(images)} completed={len(done)} pending={len(pending)}",
        flush=True,
    )

    write_header = not report_path.exists() or not args.resume
    mode = "a" if args.resume else "w"
    failure_count = 0
    with report_path.open(mode, encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("variant", "filename", "status", "returncode", "elapsed_seconds"),
        )
        if write_header:
            writer.writeheader()
            handle.flush()

        for position, image_path in enumerate(pending, start=1):
            variant = image_path.stem
            # A family range may otherwise include a reserved sibling despite
            # filtering the runner's own list. Expose only this selected image
            # to the converter; full descriptions remain explicitly available.
            input_root = shard_dir/'inputs'
            input_root.mkdir(parents=True, exist_ok=True)
            isolated_input = Path(tempfile.mkdtemp(prefix='case-', dir=input_root))
            shutil.copyfile(image_path, isolated_input/image_path.name)
            command = [
                sys.executable,
                "-m",
                "src.imageCompositeConverter",
                str(isolated_input),
                "--descriptions-path",
                str(args.descriptions_path),
                "--output-dir",
                str(shard_dir),
                "--iterations",
                str(args.iterations),
                "--start",
                variant,
                "--end",
                variant,
                "--deterministic-order",
                '--search-seconds',str(args.timeout_seconds),'--search-max-seconds',str(maximum),
            ]
            env = conversion_environment()
            env["ICC_CONVERSION_TIMEOUT_SEC"] = str(maximum)
            # Preserve diagnostics even when the supervisor kills a timed-out
            # process before Python can flush its redirected stdout.
            env["PYTHONUNBUFFERED"] = "1"
            started = time.monotonic()
            status = "completed"
            returncode = 0
            try:
                result = subprocess.run(
                    command,
                    env=env,
                    check=False,
                    timeout=maximum + 15.0,
                )
                returncode = result.returncode
                if returncode != 0:
                    status = "converter_error"
            except subprocess.TimeoutExpired:
                status = "process_timeout"
                returncode = 124
            elapsed = time.monotonic() - started
            writer.writerow(
                {
                    "variant": variant,
                    "filename": image_path.name,
                    "status": status,
                    "returncode": returncode,
                    "elapsed_seconds": f"{elapsed:.3f}",
                }
            )
            handle.flush()
            print(
                f"[CATALOG] {position}/{len(pending)} {variant}: "
                f"{status} rc={returncode} elapsed={elapsed:.1f}s",
                flush=True,
            )
            if status != "completed":
                failure_count += 1
                report_failure(variant, status, returncode)

    print(
        f"[CATALOG] finished={len(pending)} failed={failure_count} "
        f"succeeded={len(pending) - failure_count}",
        flush=True,
    )
    return 1 if failure_count else 0


if __name__ == "__main__":
    raise SystemExit(main())
