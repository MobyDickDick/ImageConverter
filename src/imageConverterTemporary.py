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
        return [(path, path.stat())]
    pending = [path]
    while pending:
        base = pending.pop()
        if not base.resolve().is_relative_to(root):
            return None
        with os.scandir(base) as entries:
            for entry in entries:
                if entry.name in {'.git', '.keep'} or entry.is_symlink():
                    return None
                stat = entry.stat(follow_symlinks=False)
                tag = getattr(stat, 'st_reparse_tag', 0)
                if tag == 0xA0000003 and entry.name in {'.venv', 'venv', 'vendor'}:
                    # A verification copy may share installed programs through
                    # a junction. Inventory the link itself, never its target.
                    files.append((Path(entry.path), stat))
                    continue
                if tag & 0x20000000:
                    return None  # Other name-surrogate links stay protected.
                if entry.is_dir(follow_symlinks=False):
                    pending.append(Path(entry.path))
                elif entry.is_file(follow_symlinks=False):
                    files.append((Path(entry.path), stat))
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
        # Fresh unrelated work must not trigger a recursive walk through an
        # installed environment; check age before inventorying its files.
        if stale and path.stat().st_mtime > now - STALE_SECONDS:
            return
        files = _safe_files(path, temporary)
        if files is None or path.name == '.keep':
            return
        if stale and max([path.stat().st_mtime, *(stat.st_mtime for _, stat in files)], default=now) > now - STALE_SECONDS:
            return
        # A workspace may explicitly lease itself across long silent computation.
        lease = None
        if path.is_dir() and (path / '.active.lock').exists():
            lease = acquire_lock(path / '.active.lock')
            if lease is None:
                return
            lease.close()
        size = sum(stat.st_size for _, stat in files)
        try:
            if path.is_dir():
                for child, stat in files:
                    if getattr(stat, 'st_reparse_tag', 0) == 0xA0000003:
                        os.rmdir(child)  # Remove only the installed-program link.
                shutil.rmtree(path)
            else:
                path.unlink()
        except OSError:
            return  # A live Windows handle or concurrent write defers cleanup.
        result['removed_bytes'] += size
        result['removed_paths'].append(path.relative_to(root).as_posix())

    def completed_snapshot(path):
        """A finished disposable verification copy need not wait a full day."""
        pointer = path / '.tmp/manual-tests/latest-rest.json'
        try:
            report = json.loads(pointer.read_text(encoding='utf-8'))
            if report.get('status') not in {'passed', 'failed', 'incomplete', 'selected_passed', 'interrupted'}:
                return False
            if not Path(report['folder']).resolve().is_relative_to(path.resolve()):
                return False  # A copied pointer does not prove this copy finished.
            lock = acquire_lock(pointer.parent / 'rest.lock')
            if lock is None:
                return False
            lock.close()
            return True
        except (OSError, ValueError, KeyError, TypeError):
            return False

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
                        # No atomic history write has an owner while we hold
                        # the exclusive lock also used by the runner.
                        remove(path)
            history_path = manual / 'cycle-history.json'
            if history_path.is_file():
                try:
                    history = json.loads(history_path.read_text(encoding='utf-8'))
                    compact = dict(history)
                    for node, row in history.items():
                        if row.get('status') in {'passed', 'xpassed'} and not row.get('problem'):
                            compact[node] = {key: row[key] for key in (
                                'nodeid', 'status', 'finished_at', 'attempts', 'seconds') if key in row}
                    if compact != history:
                        pending = history_path.with_suffix('.compact.tmp')
                        pending.write_text(json.dumps(compact, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
                        before = history_path.stat().st_size
                        pending.replace(history_path)
                        result['removed_bytes'] += max(0, before - history_path.stat().st_size)
                except (OSError, ValueError, AttributeError, TypeError):
                    pass  # Preserve unreadable or unexpected history unchanged.
        for path in list(temporary.iterdir()):
            if path.name not in {'manual-tests', '.cleanup.lock'}:
                remove(path, stale=not (path.is_dir() and completed_snapshot(path)))
        # Bytecode is regenerated by Python; never retain it at the expense of
        # a user's conversion. Only directories containing cache files qualify.
        for code in ('src', 'tests', 'tools'):
            for cache in (root / code).rglob('__pycache__'):
                if cache.is_symlink() or not cache.resolve().is_relative_to(root):
                    continue
                entries = list(cache.iterdir())
                if all(p.is_file() and not p.is_symlink() and p.suffix in {'.pyc', '.pyo'} for p in entries):
                    try:
                        size = sum(p.stat().st_size for p in entries)
                        shutil.rmtree(cache)
                    except OSError:
                        continue
                    result['removed_bytes'] += size
                    result['removed_paths'].append(cache.relative_to(root).as_posix())
        _last_cleanup[root] = tick
    except OSError:
        pass  # Cleanup is best effort; capacity checks still enforce real bytes.
    finally:
        if test_lock is not None:
            test_lock.close()
        guard.close()
    return result
