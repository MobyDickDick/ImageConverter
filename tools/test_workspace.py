"""Parent-owned, bounded and disposable workspaces for manual pytest workers."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import mkdtemp
import shutil
import stat
import time

WORKSPACE_BYTES = 64_000_000
DIAGNOSTIC_BYTES = 8_000_000


def capture_diagnostics(artifacts, attempt_dir):
    """Keep bounded log tails, not copied images or pickled render caches."""
    attempt_dir = Path(attempt_dir)
    stage = next((p for p in attempt_dir.parents if p.name in {'new', 'rest'}), attempt_dir.parent)
    used = sum(p.stat().st_size for p in stage.rglob('conversion-diagnostics.txt'))
    remaining = min(256_000, max(0, DIAGNOSTIC_BYTES - used))
    if not remaining or not Path(artifacts).exists():
        return
    target = attempt_dir / 'conversion-diagnostics.txt'
    with target.open('wb') as output:
        for path in sorted(Path(artifacts).rglob('*')):
            if not path.is_file() or (path.suffix != '.log' and path.name != 'batch_failure_summary.csv'):
                continue
            header = ('\n--- ' + path.relative_to(artifacts).as_posix() + ' ---\n').encode('utf-8')
            if remaining <= len(header):
                break
            with path.open('rb') as source:
                source.seek(max(0, path.stat().st_size - min(16_000, remaining - len(header))))
                data = header + source.read(min(16_000, remaining - len(header)))
            output.write(data)
            remaining -= len(data)


def remove_readonly(function, path, error):
    """Retry an owned read-only entry; preserve other cleanup failures."""
    if not isinstance(error[1], PermissionError):
        raise error[1]
    Path(path).chmod(stat.S_IWRITE | stat.S_IREAD | stat.S_IEXEC)
    function(path)


@contextmanager
def worker_workspace(attempt_dir, state):
    """The supervisor owns cleanup even if its worker fails or is terminated."""
    attempt_dir = Path(attempt_dir)
    attempt_dir.mkdir(parents=True, exist_ok=True)
    workspace = Path(mkdtemp(prefix='imageconverter-manual-')).resolve()
    artifacts = workspace / 'artifacts'
    removed = False
    cleanup_error = None
    try:
        yield artifacts
    finally:
        try:
            if state.get('failed'):
                capture_diagnostics(artifacts, attempt_dir)
        finally:
            try:
                # Windows scanners/renderer handles can outlive worker exit briefly.
                # Only this newly created parent-owned directory is disposable.
                for attempt in range(5):
                    try:
                        shutil.rmtree(workspace, onerror=remove_readonly)
                        removed = True
                        cleanup_error = None
                        break
                    except FileNotFoundError:
                        removed = True
                        cleanup_error = None
                        break
                    except OSError as exc:
                        cleanup_error = str(exc)
                        if attempt < 4:
                            time.sleep(.1 * (attempt + 1))
            finally:
                (attempt_dir / 'test-data-retention.json').write_text(json.dumps({
                    'temporary_workspace': str(artifacts), 'artifacts_retained': not removed,
                    'cleanup_error': cleanup_error,
                    'reason': ('Parent-owned temporary workspace released after worker exit.' if removed
                               else 'Cleanup blocked; workspace retained for later removal; test results unchanged.'),
                    'diagnostics': 'conversion-diagnostics.txt' if (attempt_dir / 'conversion-diagnostics.txt').exists() else None,
                }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
