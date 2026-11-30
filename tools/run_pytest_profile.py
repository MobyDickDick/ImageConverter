#!/usr/bin/env python3
"""Run predefined pytest profiles for stable/local workflows."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys

PROFILES = {
    "core-green": [
        "-m",
        "not blocking_conversion and not optional_fixture",
        "tests/detailtests/test_conversion_execution_helpers.py",
        "tests/detailtests/test_compact_image_subset.py",
        "tests/detailtests/test_iteration_setup_helpers.py",
        "tests/detailtests/test_quality_config_helpers.py",
    ],
    "extended": [
        "-m",
        "not blocking_conversion",
    ],
    "research": [
        "-m",
        "blocking_conversion or optional_fixture",
    ],
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shard-index', type=int, default=0)
    parser.add_argument('--shard-count', type=int, default=1)
    parser.add_argument("profile", choices=sorted(PROFILES))
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()

    if args.shard_count < 1 or not 0 <= args.shard_index < args.shard_count:
        parser.error('Invalid pytest shard')
    if args.shard_count > 1 and args.profile != 'extended':
        parser.error('Only the complete extended profile can be sharded')
    files = (sorted(str(path) for path in Path('tests').rglob('test_*.py'))
             [args.shard_index::args.shard_count] if args.shard_count > 1 else [])
    for index, value in enumerate(args.pytest_args):
        base = (value.split('=', 1)[1] if value.startswith('--basetemp=') else
                args.pytest_args[index+1] if value == '--basetemp' else None)
        if base:
            Path(base).resolve().parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", "-q", *PROFILES[args.profile], *files, *args.pytest_args]
    print("+", " ".join(cmd))
    env = dict(os.environ)
    if args.profile == 'extended':
        env['RECHECK_SATISFACTORY_ARCHIVE'] = '1'
        refreshed = subprocess.call([sys.executable, '-m', 'tools.refresh_satisfactory_archive'], env=env)
        if refreshed:
            return refreshed
    return subprocess.call(cmd, env=env)


if __name__ == "__main__":
    raise SystemExit(main())
