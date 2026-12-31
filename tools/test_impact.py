"""Conservative test selection against the last successfully tested contents."""
from __future__ import annotations

import ast
import hashlib
from importlib import metadata
import json
from pathlib import Path
import sys

BASELINE_NAME = 'last-successful-state.json'
STATE_VERSION = 1


def source_files(root):
    """Inputs covered by both the stage gate and the successful-state snapshot."""
    root = Path(root)
    files = set()
    for directory in ('src', 'tests', 'tools'):
        files.update(p for p in (root/directory).rglob('*') if p.is_file()
                     and '__pycache__' not in p.parts and p.suffix not in {'.pyc', '.pyo'})
    for pattern in ('*.bat', '*.cmd', '*.ini', 'requirements*.txt', '*.toml', '*.cfg', '.python-version'):
        files.update(p for p in root.glob(pattern) if p.is_file())
    for directory in ('artifacts/descriptions', 'artifacts/images_to_convert', 'artifacts/samples'):
        files.update(p for p in (root/directory).rglob('*') if p.is_file())
    return sorted(files)


def environment_signature():
    environment = {'executable': sys.executable, 'python': sys.version}
    for name in ('pytest', 'numpy', 'opencv-python-headless', 'Pillow', 'PyMuPDF'):
        try:
            environment[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            environment[name] = 'missing'
    return environment


def capture_state(root):
    root = Path(root)
    files = {}
    for path in source_files(root):
        content = path.read_bytes()
        relative = path.relative_to(root).as_posix()
        if relative == 'tools/manual_test_plan.json':
            # New test selectors change every task; exclusions change coverage.
            plan = json.loads(content)
            content = json.dumps({key: plan[key] for key in ('exclude_files', 'exclude_nodes')},
                                 sort_keys=True).encode('utf-8')
        files[relative] = hashlib.sha256(content).hexdigest()
    return dict(version=STATE_VERSION, files=files, environment=environment_signature())


def load_baseline(path):
    try:
        baseline = json.loads(Path(path).read_text(encoding='utf-8'))
        state = baseline['state']
        if (baseline['status'] != 'passed' or state['version'] != STATE_VERSION
                or not isinstance(state['files'], dict) or not isinstance(state['environment'], dict)
                or not state['files'] or not state['environment']
                or any(not isinstance(k, str) or not isinstance(v, str) or len(v) != 64
                       for k, v in state['files'].items())):
            return None
        return baseline
    except (OSError, ValueError, KeyError, TypeError):
        return None


def changed_files(root, baseline_path=None):
    """Compare contents, including additions and deletions, independently of Git."""
    baseline = load_baseline(baseline_path or Path(root)/'.tmp/manual-tests'/BASELINE_NAME)
    if baseline is None:
        raise ValueError('keine gültige erfolgreich geprüfte Basis gespeichert')
    current = capture_state(root)
    previous = baseline['state']
    if current['environment'] != previous['environment']:
        raise ValueError('Testumgebung gegenüber der erfolgreichen Basis verändert')
    before, after = previous['files'], current['files']
    return {path for path in before.keys() | after.keys() if before.get(path) != after.get(path)}


def baseline_candidate(report, before, after):
    """Only a complete, stable, green rest run may advance the trusted state."""
    if (report.get('stage') != 'rest' or report.get('status') != 'passed'
            or report.get('scope') == 'previous_failures' or report.get('logging_errors')
            or report.get('fingerprint') != report.get('fingerprint_after')
            or before != after or before is None):
        return None
    return dict(status='passed', state=after, report=report['folder'],
                fingerprint=report['fingerprint_after'])


def select_tests(root, tests, changes=None):
    """Return selected files and an auditable reason, falling back on uncertainty."""
    root = Path(root)
    try:
        changes = changed_files(root) if changes is None else set(changes)
    except (OSError, ValueError, KeyError) as exc:
        return tests, 'Vollauswahl: '+str(exc)
    relevant = set()
    for path in sorted(changes):
        if path.startswith('docs/') or path == 'AGENTS.md' or path.endswith('.md'):
            continue
        if (path.startswith(('src/', 'tests/')) and path.endswith('.py')
                and Path(path).name not in {'conftest.py', '__init__.py'}):
            relevant.add(path)
        else:
            return tests, 'Vollauswahl: gemeinsame Infrastruktur/Daten geändert: '+path
    if not relevant:
        return [], 'Keine testrelevanten Änderungen seit der letzten erfolgreichen Prüfung'

    sources = list((root/'src').rglob('*.py')) + list((root/'tests').rglob('*.py'))
    modules = {p.relative_to(root).as_posix(): p for p in sources}
    # Include deleted modules so their former importers remain discoverable.
    names = {p: {p[:-3].replace('/', '.'), Path(p).stem} for p in set(modules) | relevant}
    dependencies = {}
    try:
        for path, source in modules.items():
            text = source.read_text(encoding='utf-8-sig')
            tree = ast.parse(text)
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.update(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    prefix = node.module or ''
                    imports.add(prefix)
                    imports.update(prefix+'.'+alias.name for alias in node.names)
            # Text references also cover common importlib, monkeypatch and script paths.
            dependencies[path] = {other for other, aliases in names.items()
                if other != path and any(alias in imports or alias in text for alias in aliases)}
    except (OSError, UnicodeError, SyntaxError):
        return tests, 'Vollauswahl: Abhängigkeiten nicht vollständig lesbar'
    def dependents(seeds):
        affected = set(seeds)
        while True:
            added = {path for path, deps in dependencies.items() if deps & affected} - affected
            if not added:
                return affected
            affected.update(added)
    affected = dependents(relevant)
    # A changed source without any test connection must never silently disappear.
    if any(path.startswith('src/') and not set(tests) & dependents({path})
           for path in relevant):
        return tests, 'Vollauswahl: geänderter Quellcode ohne zuordenbare Tests'
    return [test for test in tests if test in affected], 'Import-/Textabhängigkeiten seit der letzten erfolgreichen Prüfung'
