"""Static function/fixture dependency graph; no test collection or execution."""
from __future__ import annotations

import ast
from collections import deque
import hashlib
from pathlib import Path
import re

from tools.test_impact import SelectionBlocked, selection_changes, MAX_AUTOMATIC_MODULES, load_baseline, BASELINE_NAME
from tools.test_changed_symbols import changed_names, current_signatures, git_signatures, literal_assignment, source_signatures, git_content


def select_test_functions(root, tests, changes=None, *, base_ref=None, before_sources=None, contracts=None):
    root = Path(root)
    automatic_changes = changes is None
    if changes is None:
        changes, comparison = selection_changes(root, base_ref)
    else:
        changes, comparison = set(changes), 'explizite Änderungen'
    changes = {p for p in changes if p.startswith(('src/', 'tools/', 'tests/', 'config/', 'web/',
        'artifacts/descriptions/', 'artifacts/images_to_convert/', 'artifacts/samples/'))
        or Path(p).suffix in {'.bat', '.cmd', '.ini', '.toml', '.cfg'} or Path(p).name.startswith('requirements')}
    if not changes:
        return {}, comparison+'; keine testrelevanten Änderungen'
    changed_definitions = {}
    change_signatures = {}
    previous = load_baseline(root/'.tmp/manual-tests'/BASELINE_NAME) if automatic_changes and base_ref is None else None
    for path in sorted(changes):
        if not path.endswith('.py'):
            continue
        try:
            if before_sources is not None and path in before_sources:
                old = source_signatures(before_sources[path])
            elif automatic_changes and (base_ref is not None or comparison.startswith('Git ')):
                old = git_signatures(root, path, base_ref or 'HEAD')
            elif previous is not None and path in previous['state'].get('symbols', {}):
                old = previous['state']['symbols'][path]
            else:
                continue  # No reconstructable old definitions: stay conservative.
            current = current_signatures(root, path)
            changed_definitions[path] = changed_names(old, current)
            change_signatures[path] = {name:dict(before=old.get(name),after=current.get(name))
                                       for name in sorted(changed_definitions[path])}
        except (OSError, SyntaxError, UnicodeError) as exc:
            raise SelectionBlocked('Geänderte Definitionen nicht lesbar: '+str(exc)) from exc
    if any(p in {'pytest.ini', 'requirements-dev.txt', 'requirements.txt'} for p in changes):
        raise SelectionBlocked('Gemeinsame Testumgebung geändert; kein automatischer Gesamtlauf.')
    files, reason = tests, 'direkte/transitive Funktions- und Fixtureabhängigkeiten'
    paths = {p.relative_to(root).as_posix(): p for directory in ('src', 'tools', 'tests')
             for p in (root/directory).rglob('*.py')}
    modules = {path[:-3].replace('/', '.').removesuffix('.__init__'): path for path in paths}
    # Deleted modules still have a name against which surviving callers resolve.
    modules.update({p[:-3].replace('/', '.'): p for p in changes if p.endswith('.py') and p not in paths})
    graph, definitions, imports, trees, fixtures, candidates = {}, {}, {}, {}, {}, {}

    def key(path, name):
        return path+'::'+name

    def import_bindings(nodes, module):
        result = {}
        package = module.split('.')[:-1]
        for node in nodes:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    result[alias.asname or alias.name.split('.')[0]] = alias.name if alias.asname else alias.name.split('.')[0]
            elif isinstance(node, ast.ImportFrom):
                prefix = node.module or ''
                if node.level:
                    prefix = '.'.join(package[:len(package)-node.level+1]+([prefix] if prefix else []))
                for alias in node.names:
                    if alias.name == '*':
                        result['*'] = prefix
                    else:
                        result[alias.asname or alias.name] = prefix+'.'+alias.name
            elif (isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
                  and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == 'deferred_module'
                  and len(node.value.args) == 1 and isinstance(node.value.args[0], ast.Constant)
                  and isinstance(node.value.args[0].value, str)):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        result[target.id] = node.value.args[0].value
        return result

    try:
        for path, source in paths.items():
            tree = ast.parse(source.read_text(encoding='utf-8-sig'))
            trees[path] = tree
            module = path[:-3].replace('/', '.')
            imports[path] = import_bindings(tree.body, module)
            definitions[path] = {}
            graph[key(path, '<init>')] = set()

            def register(body, prefix=''):
                for node in body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        name = prefix+node.name
                        definitions[path][name] = node
                        graph[key(path, name)] = set()
                        if isinstance(node, ast.ClassDef):
                            register(node.body, name+'.')
                        else:
                            fixture = next((d for d in node.decorator_list
                                if (isinstance(d, ast.Call) and ast.unparse(d.func).endswith('fixture'))
                                or ast.unparse(d).endswith('fixture')), None)
                            if fixture is not None:
                                options = {kw.arg: kw.value for kw in fixture.keywords} if isinstance(fixture, ast.Call) else {}
                                label = options.get('name')
                                label = label.value if isinstance(label, ast.Constant) else node.name
                                autouse = options.get('autouse')
                                fixtures[(path, label)] = (key(path, name), isinstance(autouse, ast.Constant) and bool(autouse.value))
                            if node.name.startswith('test_') and (not prefix or prefix.split('.')[0].startswith('Test')):
                                candidates[key(path, name)] = path+'::'+name.replace('.', '::')
                    elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                        for target in targets:
                            if isinstance(target, ast.Name):
                                definitions[path][prefix+target.id] = node
                                graph[key(path, prefix+target.id)] = set()
            register(tree.body)
    except (OSError, SyntaxError, UnicodeError) as exc:
        raise SelectionBlocked('Funktionsabhängigkeiten nicht lesbar: '+str(exc)) from exc

    def resolve(value, path, bindings, owner='', seen=None):
        seen = set() if seen is None else seen
        marker = (path, value)
        if marker in seen:
            return set()
        seen.add(marker)
        head, _, suffix = value.partition('.')
        if head == 'self' and owner:
            value = owner+'.'+suffix
        elif head in bindings:
            value = bindings[head]+('.'+suffix if suffix else '')
        elif value in definitions.get(path, {}):
            return {key(path, value)}
        elif owner and owner+'.'+value in definitions.get(path, {}):
            return {key(path, owner+'.'+value)}
        parts = value.split('.')
        for length in range(len(parts), 0, -1):
            module = '.'.join(parts[:length])
            if module in modules:
                target = modules[module]
                name = value[len(module):].lstrip('.')
                if name in definitions.get(target, {}):
                    return {key(target, name)}
                # Attributes of a known function/constant still belong to that
                # symbol, rather than to every definition in its module.
                prefixes = name.split('.')
                for end in range(len(prefixes)-1, 0, -1):
                    prefix = '.'.join(prefixes[:end])
                    if prefix in definitions.get(target, {}):
                        return {key(target, prefix)}
                if name.split('.')[0] in imports.get(target, {}):
                    return resolve(name, target, imports[target], seen=seen)
                return {key(target, '*')}
        return set()

    candidate_by_path = {}
    for symbol, selector in candidates.items():
        candidate_by_path.setdefault(selector.split('::', 1)[0], {})[symbol] = selector

    resources = {p for p in changes if not p.endswith('.py')}
    cross_language = {p.relative_to(root).as_posix():p for folder, pattern in
                      ((root/'web','*'),(root/'tests','*.cjs')) for p in folder.glob(pattern)
                      if p.is_file() and p.suffix in {'.js','.cjs','.html'}}
    resource_targets = resources | set(cross_language)
    for path, file in cross_language.items():
        literals = re.findall(r'''['"]([^'"\n]+)['"]''',file.read_text(encoding='utf-8'))
        graph['resource:'+path] = {'resource:'+other for other in resource_targets if other != path
                                  and any(Path(other).name in text or other in text for text in literals)}
    literal_modules = {}
    for module, module_path in modules.items():
        for literal in (module, module_path, Path(module_path).name, Path(module_path).stem):
            literal_modules.setdefault(literal, set()).add(key(module_path, '*'))
    for path, tree in trees.items():
        def main_guard(node):
            if not isinstance(node, ast.If) or not isinstance(node.test, ast.Compare):
                return False
            test = node.test
            if len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
                return False
            left, right = test.left, test.comparators[0]
            return ((isinstance(left, ast.Name) and left.id == '__name__'
                     and isinstance(right, ast.Constant) and right.value == '__main__')
                    or (isinstance(right, ast.Name) and right.id == '__name__'
                        and isinstance(left, ast.Constant) and left.value == '__main__'))

        module_nodes = []
        for node in tree.body:
            if main_guard(node):
                # Importing a module does not execute its CLI. Explicit script
                # references still reach main through the module's '*' node.
                module_nodes.extend(node.orelse)
            elif not isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and not literal_assignment(node):
                module_nodes.append(node)
        work = [(key(path, '<init>'), ast.Module(body=module_nodes, type_ignores=[]), '')]
        work += [(key(path, name), node, name.rsplit('.', 1)[0] if '.' in name else '') for name, node in definitions[path].items()]
        for current, node, owner in work:
            bindings = dict(imports[path])
            bindings.update(import_bindings(ast.walk(node), path[:-3].replace('/', '.')))
            deps = graph[current]
            parents = {id(child): parent for parent in ast.walk(node) for child in ast.iter_child_nodes(parent)}
            for child in ast.walk(node):
                if isinstance(child, ast.Attribute):
                    parent = parents.get(id(child))
                    if not (isinstance(parent, ast.Attribute) and parent.value is child):
                        deps.update(resolve(ast.unparse(child), path, bindings, owner))
                elif isinstance(child, ast.Name):
                    # Attribute roots are handled above; a bare module import alone
                    # does not make every function in this test file dependent.
                    parent = parents.get(id(child))
                    if not isinstance(child.ctx, ast.Load):
                        continue
                    if (isinstance(child.ctx, ast.Store) and isinstance(parent, ast.Assign)
                            and isinstance(parent.value, ast.Call) and isinstance(parent.value.func, ast.Attribute)
                            and parent.value.func.attr == 'deferred_module'):
                        continue
                    if not (isinstance(parent, ast.Attribute) and parent.value is child):
                        deps.update(resolve(child.id, path, bindings, owner))
                elif isinstance(child, ast.Constant) and isinstance(child.value, str):
                    parent = parents.get(id(child))
                    if (isinstance(parent, ast.Call) and isinstance(parent.func, ast.Attribute)
                            and parent.func.attr == 'deferred_module'):
                        continue  # Merely naming a deferred module does not load it.
                    text = child.value.replace('\\', '/')
                    for token in re.findall(r'(?:src|tools|tests)[./][A-Za-z0-9_./]+', text):
                        deps.update(resolve(token.replace('/', '.').removesuffix('.py'), path, bindings, owner))
                    deps.update(literal_modules.get(text, ()))
                    # Directory readers cover additions/deletions too; the new
                    # filename cannot already occur in the reader's source.
                    deps.update('resource:'+p for p in resource_targets if Path(p).name in text or p in text
                                or ('/' in text.rstrip('/') and p.startswith(text.rstrip('/')+'/')))
            if current != key(path, '<init>'):
                deps.add(key(path, '<init>'))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                requested = [arg.arg for arg in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs)]
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and ast.unparse(decorator.func).endswith('usefixtures'):
                        requested.extend(a.value for a in decorator.args if isinstance(a, ast.Constant) and isinstance(a.value, str))
                for (fixture_path, label), (fixture_key, autouse) in fixtures.items():
                    local = fixture_path == path
                    ancestor = Path(fixture_path).name == 'conftest.py' and Path(path).is_relative_to(Path(fixture_path).parent)
                    if (local or ancestor) and (autouse or label in requested):
                        deps.add(fixture_key)
                for label in requested:
                    if label in bindings:
                        deps.update(resolve(label, path, bindings))
                imported_autouse = {fixture_key for fixture_key, autouse in fixtures.values() if autouse}
                for label in bindings:
                    deps.update(resolve(label, path, bindings) & imported_autouse)
            if isinstance(node, ast.ClassDef):
                deps.update(key(path, name) for name in definitions[path] if name.startswith(node.name+'.'))
            deps.discard(current)
        for name, node in definitions[path].items():
            if key(path, name) in candidate_by_path.get(path, {}):
                owner = name.rsplit('.', 1)[0]+'.' if '.' in name else ''
                graph[key(path, name)].update(key(path, owner+hook) for hook in ('setup_method', 'teardown_method', 'setUp', 'tearDown', 'setup_class', 'teardown_class') if owner+hook in definitions[path])
        for symbol, selector in candidate_by_path.get(path, {}).items():
            graph[symbol].update(key(path, hook) for hook in ('setup_module', 'teardown_module', 'setup_function', 'teardown_function') if hook in definitions[path])
            for ancestor, members in definitions.items():
                if Path(ancestor).name == 'conftest.py' and Path(path).is_relative_to(Path(ancestor).parent):
                    graph[symbol].add(key(ancestor, '<init>'))
                    graph[symbol].update(key(ancestor, name) for name in members if name.startswith('pytest_'))
        if '*' in imports[path]:
            graph[key(path, '<init>')].update(resolve(imports[path]['*'], path, {}))
        graph[key(path, '*')] = {key(path, name) for name in definitions[path]} | {key(path, '<init>')}

    roots = {}
    for path in changes:
        policy_modules = {'tests/detailtests/test_function_impact.py','tests/detailtests/test_test_impact.py',
                          'tests/detailtests/test_test_impact_baseline.py','tests/detailtests/test_manual_test_runner.py'}
        policy_tests = {node for node,selector in candidates.items() if selector.split('::',1)[0] in policy_modules}
        if path == 'tools/manual_test_plan.json' and policy_tests:
            # Selection policy is data for the runner, not a product-model
            # change. Its own contracts cover policy edits directly.
            roots[path] = policy_tests
        elif path.endswith('.py'):
            roots[path] = ({key(path, name) for name in changed_definitions[path]} if path in changed_definitions else
                           {node for node in graph if node.split('::', 1)[0] == path} | {key(path, '*')})
        else:
            roots[path] = {'resource:'+path}
        if path.endswith('.py'):
            for name in roots[path]:
                if name not in graph:
                    graph.setdefault(key(path, '*'), set()).add(name)
                    member = name.split('::', 1)[1]
                    if '.' in member:
                        graph.setdefault(key(path, member.rsplit('.', 1)[0]), set()).add(name)
    reverse = {}
    for node, dependencies in graph.items():
        for dependency in dependencies:
            reverse.setdefault(dependency, set()).add(node)

    def dependents(seeds):
        affected = set(seeds)
        pending = deque(affected)
        while pending:
            for node in reverse.get(pending.popleft(), ()):
                if node not in affected:
                    affected.add(node)
                    pending.append(node)
        return affected

    contracted = set()
    contracted_tests = set()
    by_selector = {selector:node for node,selector in candidates.items()}
    seen_contracts = set()
    for contract in contracts or []:
        path = contract.get('path')
        if path not in roots or not roots[path]:
            continue
        if path in seen_contracts:
            raise SelectionBlocked('Doppelter Prüfvertrag für '+path)
        seen_contracts.add(path)
        if path not in change_signatures:
            if path.endswith('.py'):
                raise SelectionBlocked('Keine genaue Definitionsbasis für Prüfvertrag '+path)
            if before_sources is not None and path in before_sources:
                content = before_sources[path]
                before = hashlib.sha256(content.encode('utf-8')).hexdigest() if content is not None else None
            elif automatic_changes and (base_ref is not None or comparison.startswith('Git ')):
                content = git_content(root,path,base_ref or 'HEAD')
                before = hashlib.sha256(content).hexdigest() if content is not None else None
            elif previous is not None:
                before = previous['state']['files'].get(path)
            else:
                raise SelectionBlocked('Keine Datenbasis für Prüfvertrag '+path)
            file = root/path
            after = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None
            change_signatures[path] = {'<resource>':dict(before=before,after=after)}
        if contract.get('signatures') != change_signatures[path] or not contract.get('reason'):
            raise SelectionBlocked('Prüfvertrag passt nicht mehr zu den konkreten Änderungen: '+path)
        includes = contract.get('include', [])
        if not includes or any(s not in by_selector for s in includes):
            raise SelectionBlocked('Prüfvertrag benötigt konkrete vorhandene Testfunktionen: '+path)
        chosen = {by_selector[s] for s in includes}
        reachable = dependents(roots[path])
        if not chosen <= reachable:
            raise SelectionBlocked('Prüfvertrag enthält Tests ohne Änderungsbezug: '+path)
        if any(not (dependents({symbol}) & chosen) for symbol in roots[path]):
            raise SelectionBlocked('Prüfvertrag lässt eine geänderte Definition ungeprüft: '+path)
        contracted.update(roots[path])
        contracted_tests.update(chosen)
    seeds = set().union(*roots.values())
    affected = dependents(seeds - contracted) | contracted_tests
    if contracted:
        reason += '; konkrete unveränderte Prüfverträge: '+', '.join(sorted(seen_contracts))
    selected = {}
    for symbol, selector in candidates.items():
        path = selector.split('::', 1)[0]
        if path in files and symbol in affected:
            selected.setdefault(path, []).append(selector)
    for path in files:
        if path in changes and path not in changed_definitions:
            # A changed test file itself must be rechecked, including assertion changes.
            selected[path] = [s for s in candidates.values() if s.startswith(path+'::')]
        if not selected.get(path) and any(path == p for p in changes):
            raise SelectionBlocked('Keine statisch auffindbare Testfunktion in '+path)
    if not selected and any(roots.values()):
        raise SelectionBlocked('Modulabhängigkeit ohne sichere Funktionszuordnung; keine Tests gestartet.')
    for changed in changes:
        if changed.startswith('tests/') and changed in files:
            continue
        if not roots[changed]:
            continue  # Formatting/comments/docstrings changed, no executable AST.
        reached = dependents(roots[changed])
        if not set(candidates) & reached:
            raise SelectionBlocked('Keine sichere Testfunktionszuordnung für '+changed)
    if len(selected) > MAX_AUTOMATIC_MODULES:
        error = SelectionBlocked(f'{len(selected)} betroffene Module überschreiten die automatische Grenze; kein Gesamtlauf.')
        error.selected_test_functions = selected
        error.changed_definitions = {p: sorted(names) for p, names in changed_definitions.items()}
        raise error
    return selected, comparison+'; '+reason+'; ausgewählte Testfunktionen: '+str(sum(map(len, selected.values())))
