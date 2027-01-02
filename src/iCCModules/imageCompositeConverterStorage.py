"""Explicit storage limits for generated converter data.

User inputs and exports are never eviction candidates. At a full result budget a new
conversion is rejected; observers stop recording, while the current best SVG
can still be delivered. Limits are decimal bytes; the working budgets supersede the original KONS-08 cap.
"""
from __future__ import annotations

from functools import lru_cache, wraps
import gzip
import json
import os
from pathlib import Path
import shutil
import threading
import time

PROJECT_BYTES = 10_000_000_000  # Aggregate generated results; retained compatibility name.
OUTPUT_BYTES = 10_000_000_000
TEMPORARY_BYTES = 1_000_000_000
JOURNAL_BYTES = 256_000
ATTEMPT_BYTES = 1_000_000
FREE_BYTES = 64_000_000
ROOT = Path(__file__).resolve().parents[2]
WORKING_RESERVE_BYTES = 20_000_000
_lock = threading.RLock()
_runtime = threading.local()


def stored_size(path, stat):
    """Count losslessly NTFS-compressed payload by its stored size on Windows."""
    if os.name == 'nt' and getattr(stat, 'st_file_attributes', 0) & 0x800:
        return _compressed_size(os.path.abspath(path), stat.st_size, stat.st_mtime_ns,
                                stat.st_file_attributes)
    return stat.st_size


@lru_cache(maxsize=100000)
def _compressed_size(path, size, modified, attributes):
    """Unchanged compressed files need no repeated native size query."""
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        function = ctypes.windll.kernel32.GetCompressedFileSizeW
        function.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
        function.restype = wintypes.DWORD
        high = wintypes.DWORD()
        low = function(path, ctypes.byref(high))
        if low != 0xFFFFFFFF:
            return min(size, (high.value << 32) | low)
    return size


def compress_results(root=ROOT):
    """Use transparent NTFS compression: paths and uncompressed bytes stay intact.

    Directories inherit compression for future results. Unsupported volumes are
    left unchanged; capacity checks continue to enforce their actual size.
    """
    if os.name != 'nt':
        return
    import subprocess
    root = Path(root).resolve()
    for name in ('converted_images', 'gui', 'gui-free-search', 'evaluation',
                 'test-evidence', 'catalog_inventory', 'preserved_gui'):
        directory = root / 'artifacts' / name
        if not directory.is_dir() or directory.is_symlink() or getattr(directory.lstat(), 'st_file_attributes', 0) & 0x400:
            continue
        # Never let COMPACT's recursive mode reach a linked external directory.
        if any(p.is_symlink() or getattr(p.lstat(), 'st_file_attributes', 0) & 0x400 for p in directory.rglob('*')):
            continue
        try:
            subprocess.run(['compact.exe', '/C', '/I', '/Q', f'/S:{directory}'],
                           cwd=directory, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30, check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue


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


def tree_bytes(root, *, project=False, generated=False):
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
                        if generated and (
                            entry.name in {'.git', '.venv', 'venv', 'vendor', 'node_modules', '__pycache__'}
                            or Path(entry.path).relative_to(root).as_posix() in {
                                'src', 'tools', 'tests', 'web', 'docs', 'config', 'in',
                                '.github', '.vscode', '.tmp', '.pytest_cache',
                                'artifacts/images_to_convert', 'artifacts/samples',
                                'artifacts/descriptions', 'artifacts/deleted_samples',
                                'artifacts/regression_baseline', 'artifacts/preserved_checkouts',
                            }
                        ):
                            continue
                        # Installed tools stay excluded in disposable nested
                        # checkouts too, not just in the main project root.
                        if project and entry.name in {'.git', '.venv', 'venv', 'vendor'}:
                            continue
                        stack.append(entry.path)
                    elif entry.is_file(follow_symlinks=False):
                        if generated and (
                            Path(entry.name).suffix.lower() in {'.py', '.js', '.cjs', '.ts', '.md', '.bat', '.cmd', '.pyc'}
                            or entry.name in {'source.png', 'sample.svg', 'UPLOAD.png', 'description.csv', 'description.txt', 'preview-description.txt'}
                            or (Path(entry.path).parent == ROOT / 'artifacts/preserved_gui'
                                and entry.name in {'jobs.jsonl.gz', 'jobs.jsonl.xz', 'evaluation-inputs.zip'})
                            or (Path(entry.path).parent == root and root == ROOT
                                and Path(entry.name).suffix.lower() in {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.tiff', '.svg'})
                        ):
                            continue
                        try:
                            stat = entry.stat(follow_symlinks=False)
                            total += stored_size(entry.path, stat) if generated else stat.st_size
                        except FileNotFoundError:
                            pass
        except FileNotFoundError:
            pass
    return total


def ensure_capacity(directory, additional=0, *, input_bytes=0):
    """Check generated results or temporary data against independent budgets.

    Authored inputs, descriptions, code and installed dependencies are exempt.
    Scandir reuses Windows metadata; other result folders are refreshed every
    ten seconds. A new conversion always resets the snapshot.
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
    additional = max(0, additional - input_bytes)
    inside = directory.is_relative_to(ROOT)
    temporary = inside and directory.is_relative_to(ROOT / '.tmp')
    output_size = tree_bytes(directory, project=temporary, generated=inside and not temporary)
    if not inside and output_size + additional > OUTPUT_BYTES:
        raise StorageLimitError(f'Ausgabebudget ({OUTPUT_BYTES / 1_000_000:g} MB) erreicht. Ergebnisse extern sichern.')
    if not directory.is_relative_to(ROOT):
        return
    cache = getattr(_runtime, 'capacity_cache', None)
    budget_root = ROOT / '.tmp' if temporary else ROOT
    key = (ROOT, directory, temporary)
    if not cache or cache['key'] != key or time.monotonic() - cache['checked'] >= 10.:
        cache = dict(key=key, other=max(0, tree_bytes(budget_root, project=temporary, generated=not temporary) - output_size), checked=time.monotonic())
        if not temporary:
            temporary_size = tree_bytes(ROOT / '.tmp', project=True)
            if temporary_size > TEMPORARY_BYTES:
                from src.imageConverterTemporary import clean_temporary
                clean_temporary(ROOT, force=True)
                if tree_bytes(ROOT / '.tmp', project=True) > TEMPORARY_BYTES:
                    raise StorageLimitError(f'Temporärbudget ({TEMPORARY_BYTES / 1_000_000:g} MB) erreicht. Aktive oder geschützte Temporärdaten bleiben erhalten.')
        _runtime.capacity_cache = cache
    limit = TEMPORARY_BYTES if temporary else PROJECT_BYTES
    if cache['other'] + output_size + additional > limit:
        from src.imageConverterTemporary import clean_temporary
        clean_temporary(ROOT, force=True)
        output_size = tree_bytes(directory, project=temporary, generated=not temporary)
        cache['other'] = max(0, tree_bytes(budget_root, project=temporary, generated=not temporary) - output_size)
        cache['checked'] = time.monotonic()
        if not temporary and cache['other'] + output_size + additional > limit:
            if time.monotonic() - getattr(_runtime, 'last_compression', float('-inf')) >= 60:
                compress_results(ROOT)
                _runtime.last_compression = time.monotonic()
            output_size = tree_bytes(directory, generated=True)
            cache['other'] = max(0, tree_bytes(ROOT, generated=True) - output_size)
        if cache['other'] + output_size + additional > limit:
            kind = 'Temporärbudget' if temporary else 'Resultatbudget'
            raise StorageLimitError(f'{kind} ({limit / 1_000_000:g} MB) erreicht. ' + ('Hilfsdaten bereinigen.' if temporary else 'Ergebnisse extern sichern; Hilfsdatenbereinigung löscht keine Resultate.'))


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

    def write_record(self, text):
        """Return whether a whole diagnostic record was retained."""
        return append_bounded(self.path, text, limit=self.limit - self.reserve)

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
