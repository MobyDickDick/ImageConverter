"""Small, explicit storage limits for generated converter data.

User inputs and exports are never eviction candidates. At a full budget a new
conversion is rejected; observers stop recording, while the current best SVG
can still be delivered. Limits are decimal bytes, as in KONS-08.
"""
from __future__ import annotations

from functools import wraps
import gzip
import json
import os
from pathlib import Path
import shutil
import threading
import time

PROJECT_BYTES = 200_000_000
OUTPUT_BYTES = 32_000_000
JOURNAL_BYTES = 256_000
ATTEMPT_BYTES = 1_000_000
FREE_BYTES = 64_000_000
ROOT = Path(__file__).resolve().parents[2]
WORKING_RESERVE_BYTES = 20_000_000
_lock = threading.RLock()
_runtime = threading.local()


def compact_report(value):
    """Bound diagnostic timelines; keep first/last observations and honest counts.

    These lists describe generated trials, not source pixels or supplied SVGs.
    The search's in-memory population and resumable checkpoints are separate.
    """
    if isinstance(value, list):
        return [compact_report(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    omitted = dict(value.get('omitted_observations', {}))
    for key, item in value.items():
        if key in {'improvement_history', 'strategy_transitions'} and isinstance(item, list) and len(item) > 8:
            result[key] = [compact_report(row) for row in item[:4] + item[-4:]]
            omitted[key] = omitted.get(key, 0) + len(item) - 8
        elif key != 'omitted_observations':
            result[key] = compact_report(item)
    if omitted:
        result['omitted_observations'] = omitted
    return result


class StorageLimitError(OSError):
    pass


def json_document_path(path):
    path = Path(path)
    compressed = path.with_suffix(path.suffix + '.gz')
    return path if path.is_file() or not compressed.is_file() else compressed


def read_json_document(path, default=None):
    path = json_document_path(path)
    if not path.is_file():
        return default
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig') as stream:
        return json.load(stream)


def tree_bytes(root, *, project=False):
    root = Path(root)
    total = 0
    if not root.exists():
        return 0
    stack = [str(root)]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        # Installed tools stay excluded in disposable nested
                        # checkouts too, not just in the main project root.
                        if project and entry.name in {'.git', '.venv', 'venv', 'vendor'}:
                            continue
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        try:
                            total += entry.stat(follow_symlinks=False).st_size
                        except FileNotFoundError:
                            pass
        except FileNotFoundError:
            pass
    return total


def ensure_capacity(directory, additional=0):
    """Check current output bytes; periodically refresh other project data.

    Scandir reuses Windows directory-entry metadata. Only the current output
    changes on every write; rescanning all uploads/fixtures then would consume
    the conversion budget itself. A new conversion always resets the snapshot.
    """
    directory = Path(directory).resolve()
    if directory.is_relative_to(ROOT):
        from src.imageConverterTemporary import clean_temporary
        clean_temporary(ROOT)
    existing = directory
    while not existing.exists():
        existing = existing.parent
    if shutil.disk_usage(existing).free < FREE_BYTES + additional:
        raise StorageLimitError('Zu wenig freier Speicher; Konvertierung sicher angehalten.')
    output_size = tree_bytes(directory)
    if output_size + additional > OUTPUT_BYTES:
        raise StorageLimitError('Ausgabebudget (32 MB) erreicht. Ergebnisse sichern und Hilfsdaten bereinigen.')
    if not directory.is_relative_to(ROOT):
        return
    cache = getattr(_runtime, 'capacity_cache', None)
    key = (ROOT, directory)
    if not cache or cache['key'] != key or time.monotonic() - cache['checked'] >= 10.:
        cache = dict(key=key, other=max(0, tree_bytes(ROOT, project=True) - output_size), checked=time.monotonic())
        _runtime.capacity_cache = cache
    if cache['other'] + output_size + additional > PROJECT_BYTES:
        from src.imageConverterTemporary import clean_temporary
        clean_temporary(ROOT, force=True)
        cache['other'] = max(0, tree_bytes(ROOT, project=True) - output_size)
        cache['checked'] = time.monotonic()
        if cache['other'] + output_size + additional > PROJECT_BYTES:
            raise StorageLimitError('Projektbudget (200 MB ohne Git/Programme) erreicht. Keine weitere Konvertierung gestartet.')


def append_bounded(path, text, *, limit=JOURNAL_BYTES, priority=False):
    """Append whole UTF-8 records only. A saturated diagnostic is optional."""
    path = Path(path)
    data = text.encode('utf-8')
    with _lock:
        size = path.stat().st_size if path.exists() else 0
        if size + len(data) > limit:
            if not priority or len(data) > limit:
                return False
            # Preserve complete initial records and the final accounting; never
            # leave a partial JSON line or grow a chain of rotated log files.
            prefix = path.read_bytes()[:limit - len(data)]
            prefix = prefix[:prefix.rfind(b'\n') + 1]
            with path.open('wb') as stream:
                stream.write(prefix + data)
            return True
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('ab') as stream:
            stream.write(data)
    return True


class BoundedTextLog:
    def __init__(self, path, *, limit=JOURNAL_BYTES, reserve=0):
        self.path, self.limit, self.reserve = Path(path), limit, reserve
        self.closed = False

    def write(self, text):
        append_bounded(self.path, text, limit=self.limit - self.reserve)
        return len(text)

    def write_important(self, text):
        append_bounded(self.path, text, limit=self.limit)
        return len(text)

    def write_final(self, text):
        append_bounded(self.path, text, limit=self.limit, priority=True)
        return len(text)

    def flush(self):
        pass

    def close(self):
        self.closed = True


def bounded_journal(path, *, limit=JOURNAL_BYTES, reserve=0):
    return BoundedTextLog(path, limit=limit, reserve=reserve)


def check_runtime_capacity(*, force=False):
    directory = getattr(_runtime, 'directory', None) or os.environ.get('ICC_STORAGE_OUTPUT_ROOT')
    if directory and (force or time.monotonic() - getattr(_runtime, 'checked', 0.) >= .5):
        ensure_capacity(directory)
        _runtime.checked = time.monotonic()


def ensure_write_capacity(size):
    """Reserve room for a complete new file (including atomic replacement)."""
    directory = getattr(_runtime, 'directory', None) or os.environ.get('ICC_STORAGE_OUTPUT_ROOT')
    if directory:
        ensure_capacity(directory, additional=size)


def wait_with_storage_budget(process, *, timeout, directory):
    """Supervise even native/child writes; the caller owns process-tree cleanup."""
    import subprocess
    deadline = time.monotonic() + timeout
    while True:
        ensure_capacity(directory)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(process.args, timeout)
        try:
            result = process.wait(timeout=min(.5, remaining))
            ensure_capacity(directory)
            return result
        except subprocess.TimeoutExpired:
            if time.monotonic() >= deadline:
                raise


def prune_run_archive(archive):
    """Retain the published revision and exactly its reachable object graph."""
    root = archive.root.resolve()
    reports = archive.reports.resolve()
    latest = root / 'latest_checkpoint.json'
    if not latest.is_file():
        return
    payload = json.loads(latest.read_text(encoding='utf-8'))
    keep, pending = set(), [payload]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
        elif isinstance(value, str) and value.startswith('runs/'):
            path = (reports / value).resolve()
            if not path.is_relative_to(root) or path in keep or not path.is_file():
                continue
            keep.add(path)
            try:
                pending.append(json.loads(path.read_bytes()))
            except (ValueError, UnicodeDecodeError):
                pass
    # checkpoint.json in the current revision is useful for inspection too.
    revisions = root / 'revisions'
    live = {p.parent for p in keep if p.is_relative_to(revisions)}
    for revision in revisions.iterdir() if revisions.exists() else ():
        if revision.is_dir() and revision.resolve() not in live and not revision.is_symlink():
            shutil.rmtree(revision)
    for path in (root / 'objects').iterdir() if (root / 'objects').exists() else ():
        if path.is_file() and path.resolve() not in keep and not path.is_symlink():
            path.unlink()


def retain_catalog_report(directory, current):
    """Evict only obsolete, positively identified generated quality reports."""
    import re
    directory = Path(directory).resolve()
    for folder in directory.iterdir():
        if folder.name == current or not re.fullmatch(r'[0-9a-f]{32}', folder.name):
            continue
        report = folder / 'report'
        summary = report / 'summary.json'
        if folder.is_symlink() or report.is_symlink() or not summary.is_file():
            continue
        try:
            owned = json.loads(summary.read_text(encoding='utf-8')).get('schema') == 'catalog_inventory_v1'
        except (ValueError, OSError):
            continue
        if owned and report.resolve().is_relative_to(directory):
            shutil.rmtree(report)
            for name in ('console.log', 'progress.json'):
                (folder / name).unlink(missing_ok=True)
            if not any(folder.iterdir()):
                folder.rmdir()


def retain_completed_runs(archive):
    """Keep the current and one previous completed run; leave partial runs alone."""
    import re
    runs = archive.root.parent
    completed = []
    for folder in runs.iterdir():
        if folder == archive.root or folder.is_symlink() or not folder.is_dir():
            continue
        if not re.fullmatch(r'catalog-\d{8}T\d{6}Z-[0-9a-f]{8}', folder.name):
            continue
        try:
            checkpoint = folder / 'latest_checkpoint.json'
            payload = json.loads(checkpoint.read_text(encoding='utf-8'))
            if payload.get('schema_version') != 'conversion_checkpoint_v2' or payload.get('stage') != 'complete':
                continue
            if any(p.name not in {'objects', 'revisions', 'run.json', 'latest_checkpoint.json'} for p in folder.iterdir()):
                continue
            completed.append((checkpoint.stat().st_mtime_ns, folder))
        except (OSError, ValueError):
            continue
    for _, folder in sorted(completed, reverse=True)[1:]:
        if folder.resolve().is_relative_to(runs.resolve()):
            shutil.rmtree(folder)


def conversion_storage(function):
    """Guard direct batch entry as well as GUI/CLI calls, with exit accounting."""
    @wraps(function)
    def wrapped(*args, **kwargs):
        import inspect
        bound = inspect.signature(function).bind(*args, **kwargs)
        output = bound.arguments.get('output_root') or ROOT / 'artifacts/converted_images'
        _runtime.capacity_cache = None
        ensure_capacity(output)
        previous = getattr(_runtime, 'directory', None)
        _runtime.directory = output
        try:
            return function(*args, **kwargs)
        finally:
            _runtime.directory = previous
    return wrapped
