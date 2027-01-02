"""Compare Python definitions, without treating a body edit as a module edit."""
from __future__ import annotations

import ast
import copy
import hashlib
from pathlib import Path
import subprocess


def literal_assignment(node):
    if not isinstance(node, (ast.Assign, ast.AnnAssign)):
        return False
    targets = node.targets if isinstance(node,ast.Assign) else [node.target]
    if not all(isinstance(target,ast.Name) for target in targets):
        return False  # Destructuring/attribute stores remain initializer effects.
    try:
        ast.literal_eval(node.value)
    except (ValueError, TypeError, SyntaxError):
        return False
    return not isinstance(node, ast.AnnAssign) or not any(isinstance(n, ast.Call) for n in ast.walk(node.annotation))


def source_signatures(source):
    tree = ast.parse(source)
    result = {}

    class StripDocs(ast.NodeTransformer):
        def generic_visit(self, node):
            node = super().generic_visit(node)
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
                    node.body = node.body[1:]
            return node

    tree = StripDocs().visit(tree)

    def save(name, node):
        result[name] = hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()

    def register(body, prefix=''):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                save(prefix+node.name, node)
            elif isinstance(node, ast.ClassDef):
                header = copy.copy(node)
                header.body = [n for n in node.body if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))
                               and not literal_assignment(n)]
                save(prefix+node.name, header)
                register(node.body, prefix+node.name+'.')
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                for target in node.targets if isinstance(node, ast.Assign) else [node.target]:
                    if isinstance(target, ast.Name):
                        save(prefix+target.id, node)

    register(tree.body)
    # Literal assignments are represented by their own names. Their stores do
    # not make every function in the module dependent on those constants.
    init = [n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and not literal_assignment(n)]
    save('<init>', ast.Module(body=init, type_ignores=[]))
    return result


def changed_names(before, after):
    return {name for name in before.keys() | after.keys() if before.get(name) != after.get(name)}


def git_signatures(root, path, ref):
    source = git_content(root, path, ref)
    return source_signatures(source.decode('utf-8-sig')) if source is not None else {}


def git_content(root, path, ref):
    commit = subprocess.check_output(['git', 'rev-parse', '--verify', ref+'^{commit}'], cwd=root,
                                     stderr=subprocess.PIPE, text=True).strip()
    known = subprocess.run(['git', 'cat-file', '-e', commit+':'+path], cwd=root, capture_output=True)
    if known.returncode:
        # New files have no previous symbols; every new definition is changed.
        return None
    return subprocess.check_output(['git', 'show', commit+':'+path], cwd=root)


def current_signatures(root, path):
    source = Path(root)/path
    return source_signatures(source.read_text(encoding='utf-8-sig')) if source.is_file() else {}
