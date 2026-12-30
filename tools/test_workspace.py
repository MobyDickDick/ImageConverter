"""Parent-owned, bounded and disposable workspaces for manual pytest workers."""
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory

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


@contextmanager
def worker_workspace(attempt_dir, state):
    """The supervisor owns cleanup even if its worker fails or is terminated."""
    attempt_dir = Path(attempt_dir)
    attempt_dir.mkdir(parents=True, exist_ok=True)
    workspace = TemporaryDirectory(prefix='imageconverter-manual-')
    artifacts = Path(workspace.name) / 'artifacts'
    removed = False
    try:
        yield artifacts
    finally:
        try:
            if state.get('failed'):
                capture_diagnostics(artifacts, attempt_dir)
        finally:
            try:
                workspace.cleanup()
                removed = True
            finally:
                (attempt_dir / 'test-data-retention.json').write_text(json.dumps({
                    'temporary_workspace': str(artifacts), 'artifacts_retained': not removed,
                    'reason': 'Parent-owned temporary workspace released after worker exit, including failures/blocked workers.',
                    'diagnostics': 'conversion-diagnostics.txt' if (attempt_dir / 'conversion-diagnostics.txt').exists() else None,
                }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
