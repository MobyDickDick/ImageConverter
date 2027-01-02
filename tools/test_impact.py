"""Conservative test selection against the last successfully tested contents."""
from __future__ import annotations

import ast
import hashlib
from importlib import metadata
import json
from pathlib import Path
import sys
import subprocess
import re

BASELINE_NAME = 'last-successful-state.json'
STATE_VERSION = 1
MAX_AUTOMATIC_MODULES = 25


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
    from tools.test_changed_symbols import source_signatures
    root = Path(root)
    files = {}
    symbols = {}
    for path in source_files(root):
        content = path.read_bytes()
        relative = path.relative_to(root).as_posix()
        if relative == 'tools/manual_test_plan.json':
            # New test selectors change every task; exclusions change coverage.
            plan = json.loads(content)
            content = json.dumps({key: plan.get(key,[]) for key in ('exclude_files', 'exclude_nodes','rest_contracts')},
                                 sort_keys=True).encode('utf-8')
        files[relative] = hashlib.sha256(content).hexdigest()
        if path.suffix == '.py':
            try:
                symbols[relative] = source_signatures(content.decode('utf-8-sig'))
            except (SyntaxError, UnicodeError):
                pass  # An unavailable old AST cannot justify a narrow selection.
    return dict(version=STATE_VERSION, files=files, symbols=symbols, environment=environment_signature())


def load_baseline(path):
    try:
        baseline = json.loads(Path(path).read_text(encoding='utf-8'))
        state = baseline['state']
        if not isinstance(state,dict):
            return None
        symbols = state.get('symbols', {})
        if (not isinstance(symbols, dict) or any(not isinstance(name,str) or not isinstance(members,dict)
                or any(not isinstance(key,str) or not isinstance(value,str) or len(value)!=64
                       for key,value in members.items()) for name,members in symbols.items())):
            return None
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


class SelectionBlocked(ValueError):
    """No trustworthy bounded selection; never silently start the entire suite."""


def git_changes(root, ref='HEAD'):
    """First use compares the actual working tree with an explicit Git commit."""
    try:
        commit = subprocess.check_output(['git', 'rev-parse', '--verify', ref+'^{commit}'],
                                         cwd=root, stderr=subprocess.PIPE, text=True).strip()
        changed = subprocess.check_output(['git', 'diff', '--name-only', '-z', commit, '--'], cwd=root)
        added = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', '-z'], cwd=root)
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SelectionBlocked('Keine Vergleichsbasis verfügbar; Git-Referenz oder gespeicherte Basis erforderlich.') from exc
    paths = {p.decode('utf-8') for p in (changed+added).split(b'\0') if p}
    plan_path = 'tools/manual_test_plan.json'
    if plan_path in paths:
        try:
            old = json.loads(subprocess.check_output(['git', 'show', commit+':'+plan_path], cwd=root))
            new = json.loads((Path(root)/plan_path).read_text(encoding='utf-8'))
            if all(old.get(key,[]) == new.get(key,[]) for key in ('exclude_files', 'exclude_nodes','rest_contracts')):
                paths.remove(plan_path)
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass  # An unreadable/new policy remains a relevant change.
    return paths, commit


def selection_changes(root, base_ref=None):
    path = Path(root)/'.tmp/manual-tests'/BASELINE_NAME
    if base_ref is not None or not path.exists():
        changed, commit = git_changes(root, base_ref or 'HEAD')
        return changed, 'Git '+commit+' (Änderungsprüfung; keine Gesamtfreigabe)'
    try:
        return changed_files(root, path), 'letzte erfolgreiche Änderungsprüfung'
    except (OSError, ValueError, KeyError) as exc:
        raise SelectionBlocked(str(exc)) from exc


def select_tests(root, tests, changes=None, *, base_ref=None):
    """Trace reverse imports and explicit resource references, never expand on error."""
    root = Path(root)
    reason = 'explizite Änderungen'
    if changes is None:
        changes, reason = selection_changes(root, base_ref)
    changes = set(changes)
    relevant = {p for p in changes if not (p.startswith('docs/') or p == 'AGENTS.md' or p.endswith('.md'))}
    # Generated results do not change the source/test dependency graph.
    relevant = {p for p in relevant if p.startswith(('src/', 'tests/', 'tools/', 'config/',
        'web/', 'artifacts/descriptions/', 'artifacts/images_to_convert/', 'artifacts/samples/'))
        or Path(p).suffix in {'.bat', '.cmd', '.ini', '.toml', '.cfg'} or Path(p).name.startswith('requirements')}
    if not relevant:
        return [], 'Keine testrelevanten Änderungen; '+reason
    if any(Path(p).name == 'conftest.py' or p in {'pytest.ini', 'requirements-dev.txt', 'requirements.txt'} for p in relevant):
        raise SelectionBlocked('Gemeinsame Testumgebung geändert; Umfang ausdrücklich mit --full wählen.')
    sources = [p for directory in ('src', 'tests', 'tools') for p in (root/directory).rglob('*.py')]
    modules = {p.relative_to(root).as_posix(): p for p in sources}
    names = {}
    for path in set(modules) | relevant:
        if path.endswith('.py'):
            name = path[:-3].replace('/', '.')
            names[path] = name.removesuffix('.__init__')
    dependencies = {}
    by_name = {name: path for path, name in names.items()}
    by_literal = {}
    for path in set(modules) | relevant:
        for literal in (path, Path(path).name, Path(path).stem):
            by_literal.setdefault(literal, set()).add(path)
    resources = relevant - set(names)
    try:
        for path, source in modules.items():
            text = source.read_text(encoding='utf-8-sig')
            tree = ast.parse(text)
            imports, strings = set(), set()
            package = names[path].split('.') if path.endswith('/__init__.py') else names[path].split('.')[:-1]
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imports.update(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    prefix = node.module or ''
                    if node.level:
                        prefix = '.'.join(package[:len(package)-node.level+1] + ([prefix] if prefix else []))
                    imports.add(prefix)
                    imports.update(prefix+'.'+alias.name for alias in node.names)
                elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                    strings.add(node.value.replace('\\', '/'))
            deps = set()
            for name in imports:
                if name in by_name:
                    deps.add(by_name[name])
                for package_path, package_name in names.items():
                    if package_path.endswith('/__init__.py') and name.startswith(package_name+'.'):
                        deps.add(package_path)
            for value in strings:
                deps.update(by_literal.get(value, ()))
                for token in re.findall(r'(?:src|tools|tests)[./][A-Za-z0-9_./]+', value):
                    deps.update(by_literal.get(token, ()))
                    name = token.replace('/', '.').removesuffix('.py')
                    while '.' in name:
                        if name in by_name:
                            deps.add(by_name[name])
                            break
                        name = name.rsplit('.', 1)[0]
            deps.update(other for other in resources if Path(other).name in text)
            deps.discard(path)
            dependencies[path] = deps
    except (OSError, UnicodeError, SyntaxError) as exc:
        raise SelectionBlocked('Abhängigkeiten nicht vollständig lesbar: '+str(exc)) from exc
    def dependents(seeds):
        affected = set(seeds)
        while True:
            added = {path for path, deps in dependencies.items() if deps & affected} - affected
            if not added:
                return affected
            affected.update(added)
    for path in relevant:
        if path.startswith('tests/') and path.endswith('.py') and Path(path).name != 'conftest.py':
            continue
        if not set(tests) & dependents({path}):
            raise SelectionBlocked('Keine Testzuordnung für '+path+'; Referenz ergänzen oder --full ausdrücklich wählen.')
    affected = dependents(relevant)
    selected = [test for test in tests if test in affected]
    if len(selected) > MAX_AUTOMATIC_MODULES:
        raise SelectionBlocked(f'{len(selected)} betroffene Testmodule überschreiten die automatische Grenze von {MAX_AUTOMATIC_MODULES}; kein Gesamtlauf gestartet.')
    return selected, reason+'; geändert: '+', '.join(sorted(relevant))+'; direkte/transitive Tests: '+str(len(selected))
