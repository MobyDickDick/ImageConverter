"""Lossless, on-demand packaging of historical evaluation reports.

Original images, vectors, manifests, seals and active descriptions stay in place.
Large generated tables/profiles/reports are restored byte-for-byte for their
tests or explicitly with ``python -m tools.evaluation_metadata --restore STUDY``.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[1]
GENERATED = {'summary.json', 'report.json', 'plan.json', 'results.json'}


def paths(root):
    root = Path(root).resolve()
    folder = root / 'tests/fixtures/evaluation-metadata'
    return root, folder, folder / 'index.json'


def pack(root=ROOT):
    root, folder, index_path = paths(root)
    if index_path.exists():
        raise ValueError('Existing evidence index; refusing to overwrite')
    folder.mkdir(parents=True, exist_ok=True)
    index = {}
    before = after = 0
    for study in sorted((root / 'artifacts/evaluation').iterdir()):
        if not study.is_dir() or study.name == 'kons01_2026-12-30':
            continue
        selected = [p for p in study.rglob('*') if p.is_file() and (
            p.name in GENERATED or p.suffix.lower() in {'.xml', '.csv', '.jsonl'})]
        if not selected:
            continue
        archive = folder / (study.name + '.tar.xz')
        entries = {}
        with tarfile.open(archive, 'w:xz', preset=6) as stream:
            for source in selected:
                if source.is_symlink() or not source.resolve().is_relative_to(study.resolve()):
                    raise ValueError(f'Linked evidence: {source}')
                data = source.read_bytes()
                name = source.relative_to(root).as_posix()
                header = tarfile.TarInfo(name)
                header.size = len(data)
                stream.addfile(header, io.BytesIO(data))
                entries[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                before += len(data)
        with tarfile.open(archive, 'r:xz') as stream:
            for member in stream:
                assert member.name in entries and member.isfile()
                assert hashlib.sha256(stream.extractfile(member).read()).hexdigest() == entries[member.name]['sha256']
        index[study.name] = {'archive': archive.name, 'files': entries}
        after += archive.stat().st_size
    # Publish the full index before removing any verified report.
    index_path.write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    for study in index.values():
        for name, entry in study['files'].items():
            source = root / name
            if hashlib.sha256(source.read_bytes()).hexdigest() != entry['sha256']:
                raise ValueError(f'Evidence changed during packaging: {source}')
            source.unlink()
    return {'studies': len(index), 'original_bytes': before, 'packed_bytes': after}


def restore(studies, *, root=ROOT, registry=None):
    root, folder, index_path = paths(root)
    if not index_path.is_file():
        return 0
    index = json.loads(index_path.read_text(encoding='utf-8'))
    owned = json.loads(Path(registry).read_text(encoding='utf-8')) if registry and Path(registry).exists() else {}
    count = 0
    for name in studies:
        if name not in index:
            raise ValueError(f'Unknown evidence study: {name}')
        entry = index[name]
        archive = folder / entry['archive']
        if archive.parent != folder:
            raise ValueError('Invalid evidence archive')
        with tarfile.open(archive, 'r:xz') as stream:
            for member in stream:
                expected = entry['files'].get(member.name)
                target = (root / member.name).resolve()
                if not expected or not member.isfile() or not target.is_relative_to(root / 'artifacts/evaluation' / name):
                    raise ValueError('Invalid evidence member')
                if target.exists():
                    continue  # Never overwrite local corrections or claim ownership.
                data = stream.extractfile(member).read()
                if hashlib.sha256(data).hexdigest() != expected['sha256']:
                    raise ValueError(f'Evidence hash mismatch: {member.name}')
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                count += 1
                if registry:
                    owned[member.name] = expected['sha256']
    if registry:
        registry = Path(registry)
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(json.dumps(owned, separators=(',', ':')), encoding='utf-8')
    return count


def ensure_file(path, *, root=ROOT):
    """Restore one hash-pinned input on demand, never regenerate or overwrite it."""
    root, folder, index_path = paths(root)
    target = (root / path).resolve()
    if target.is_file():
        return target
    if not target.is_relative_to(root / 'artifacts/evaluation') or not index_path.is_file():
        raise FileNotFoundError(target)
    relative = target.relative_to(root).as_posix()
    index = json.loads(index_path.read_text(encoding='utf-8'))
    study = next((entry for entry in index.values() if relative in entry['files']), None)
    if study is None:
        raise FileNotFoundError(target)
    archive = folder / study['archive']
    if archive.parent != folder:
        raise ValueError('Invalid evidence archive')
    with tarfile.open(archive, 'r:xz') as stream:
        member = stream.getmember(relative)
        if not member.isfile():
            raise ValueError('Invalid evidence member')
        data = stream.extractfile(member).read()
    digest = study['files'][relative]['sha256']
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('Evidence hash mismatch: '+relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive create also preserves corrections made while the archive was read.
    try:
        with target.open('xb') as output:
            output.write(data)
    except FileExistsError:
        return target
    registry = os.environ.get('ICC_EVIDENCE_REGISTRY')
    if registry:
        registry = Path(registry)
        owned = json.loads(registry.read_text(encoding='utf-8')) if registry.exists() else {}
        owned[relative] = digest
        registry.parent.mkdir(parents=True, exist_ok=True)
        registry.write_text(json.dumps(owned), encoding='utf-8')
    return target


def release(registry, *, root=ROOT):
    root, _, index_path = paths(root)
    registry = Path(registry)
    if not registry.exists() or not index_path.exists():
        return
    allowed = {p: row['sha256'] for study in json.loads(index_path.read_text(encoding='utf-8')).values()
               for p, row in study['files'].items()}
    for name, digest in json.loads(registry.read_text(encoding='utf-8')).items():
        target = (root / name).resolve()
        if allowed.get(name) != digest or not target.is_relative_to(root / 'artifacts/evaluation'):
            raise ValueError('Invalid evidence cleanup record')
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            target.unlink()
    registry.unlink()


def prepare_for_test(test_file, registry, *, root=ROOT):
    root, _, index_path = paths(root)
    if not index_path.exists():
        return
    pending, seen, text = [Path(test_file)], set(), []
    # Test imports of tools often expose their EVIDENCE constant. Resolve those
    # statically; never import a benchmark or start an evaluation to find data.
    while pending:
        source = pending.pop().resolve()
        if source in seen or not source.is_file():
            continue
        seen.add(source)
        code = source.read_text(encoding='utf-8-sig')
        text.append(code)
        try:
            tree = ast.parse(code)
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
            for name in names:
                if name.startswith('tools.'):
                    pending.append(root / (name.replace('.', '/') + '.py'))
            if isinstance(node, ast.ImportFrom) and node.module == 'tools':
                pending.extend(root / 'tools' / (a.name + '.py') for a in node.names)
    code = '\n'.join(text)
    studies = [name for name in json.loads(index_path.read_text(encoding='utf-8')) if name in code]
    restore(studies, root=root, registry=registry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', action='store_true')
    parser.add_argument('--restore', nargs='+', metavar='STUDY')
    args = parser.parse_args()
    if args.pack:
        print(json.dumps(pack(), indent=2))
    elif args.restore:
        print('Restored files:', restore(args.restore))
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
