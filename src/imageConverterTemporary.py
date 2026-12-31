"""Bounded retention of disposable project work; never follows links."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import time

STALE_SECONDS = 24 * 60 * 60
_last_cleanup = {}


def acquire_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('a+b')
    try:
        stream.seek(0)
        if not stream.read(1):
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        return None
    return stream


def _safe_files(path, root):
    if path.is_symlink() or not path.resolve().is_relative_to(root):
        return None
    files = []
    if not path.is_dir():
        return [path]
    for base, dirs, names in os.walk(path, followlinks=False):
        for name in [*dirs, *names]:
            child = Path(base) / name
            if child.is_symlink() or not child.resolve().is_relative_to(root):
                return None
        if '.git' in dirs or '.git' in names or '.keep' in names:
            return None
        files.extend(Path(base) / name for name in names)
    return files


def clean_temporary(root, *, tests_locked=False, force=False, now=None):
    """Keep latest new/rest reports and unchanged error history; skip active work.

    The runner calls with tests_locked only while owning rest.lock. Other callers
    must acquire that same lock before touching any manual-test files. Unknown
    scratch data needs a full day without writes; .keep protects intentional work.
    """
    root = Path(root).resolve()
    temporary = root / '.tmp'
    if not temporary.is_dir() or temporary.is_symlink():
        return {'removed_bytes': 0, 'removed_paths': [], 'active_tests': False}
    tick = time.monotonic()
    if not force and tick - _last_cleanup.get(root, float('-inf')) < 60:
        return {'removed_bytes': 0, 'removed_paths': [], 'throttled': True}
    guard = acquire_lock(temporary / '.cleanup.lock')
    if guard is None:
        return {'removed_bytes': 0, 'removed_paths': [], 'busy': True}
    test_lock = None
    result = {'removed_bytes': 0, 'removed_paths': [], 'active_tests': False}
    now = time.time() if now is None else now

    def remove(path, *, stale=False):
        files = _safe_files(path, temporary)
        if files is None or path.name == '.keep':
            return
        if stale and max([path.stat().st_mtime, *(p.stat().st_mtime for p in files)], default=now) > now - STALE_SECONDS:
            return
        # A workspace may explicitly lease itself across long silent computation.
        lease = None
        if path.is_dir() and (path / '.active.lock').exists():
            lease = acquire_lock(path / '.active.lock')
            if lease is None:
                return
            lease.close()
        size = sum(p.stat().st_size for p in files)
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        except OSError:
            return  # A live Windows handle or concurrent write defers cleanup.
        result['removed_bytes'] += size
        result['removed_paths'].append(path.relative_to(root).as_posix())

    try:
        manual = temporary / 'manual-tests'
        if not tests_locked:
            test_lock = acquire_lock(manual / 'rest.lock')
        result['active_tests'] = not tests_locked and test_lock is None
        if not result['active_tests']:
            keep = set()
            readable = True
            for stage in ('new', 'rest'):
                pointer = manual / f'latest-{stage}.json'
                if not pointer.exists():
                    continue
                try:
                    report = json.loads(pointer.read_text(encoding='utf-8'))
                    folder = Path(report['folder']).resolve()
                    if folder.is_relative_to(manual.resolve()):
                        keep.add(folder.relative_to(manual.resolve()).parts[0])
                except (OSError, ValueError, KeyError, IndexError):
                    readable = False
            if readable:
                for path in list(manual.iterdir()):
                    if path.is_dir() and re.fullmatch(r'\d{8}-\d{6}-[0-9a-f]{8}', path.name) and path.name not in keep:
                        remove(path)
                    elif path.is_file() and path.name.endswith('.tmp'):
                        # Interrupted atomic history/report writes have no owner
                        # once we hold the same exclusive lock as the runner.
                        remove(path)
        for path in list(temporary.iterdir()):
            if path.name not in {'manual-tests', '.cleanup.lock'}:
                remove(path, stale=True)
        _last_cleanup[root] = tick
    except OSError:
        pass  # Cleanup is best effort; capacity checks still enforce real bytes.
    finally:
        if test_lock is not None:
            test_lock.close()
        guard.close()
    return result
