"""Compact obsolete GUI runs without losing uploads, templates or final vectors.

Run with --apply only while the GUI is stopped. Every retained file is hashed
and verified before any job is removed. The manifest keeps the complete job
metadata and original relative names; identical bytes are stored only once.
"""
from __future__ import annotations

import argparse
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import tarfile

ROOT = Path(__file__).resolve().parents[1]
JOB = re.compile(r"[0-9a-f]{32}")
KEEP = {"source.png", "sample.svg", "result.svg", "seed-best.svg",
        "manual-preview.svg", "live-preview.svg", "geometric-draft.svg",
        "description.txt", "preview-description.txt", "best-observed.svg"}


def compact_job_metadata(job):
    """Retain authored metadata; summarize old generated sample-search details."""
    def metrics(value, depth=2):
        if not isinstance(value, dict):
            return value
        result, omitted = {}, {}
        for key, item in value.items():
            if item is None or isinstance(item, (str, int, float, bool)):
                result[key] = item
            elif isinstance(item, dict) and depth > 0:
                result[key] = metrics(item, depth - 1)
            elif isinstance(item, list) and len(item) <= 8 and all(v is None or isinstance(v, (str, int, float, bool)) for v in item):
                result[key] = item
            else:
                omitted[key] = len(item) if isinstance(item, (list, dict)) else 1
        if omitted:
            result['archived_detail_counts'] = omitted
        return result
    result = dict(job)
    if isinstance(result.get('sample_report'), dict):
        result['sample_report'] = metrics(result['sample_report'])
        result['archived_sample_report'] = 'Generated trial detail summarized by KONS-08; source, supplied template and final SVG retained unchanged.'
    return result


@lru_cache(maxsize=100000)
def _checked_parent(root, parent):
    resolved = parent.resolve()
    if resolved != root and not resolved.is_relative_to(root):
        raise ValueError(f"Unsafe cleanup parent: {parent}")
    return resolved


def confined(root, path):
    root, path = Path(os.path.abspath(root)), Path(os.path.abspath(path))
    if path == root or not path.is_relative_to(root) or path.is_symlink():
        raise ValueError(f"Unsafe cleanup target: {path}")
    _checked_parent(root, path.parent)
    # Junctions are possible for directories too; check those once, not once
    # for every one of their small protected files.
    if path.is_dir() and not path.resolve().is_relative_to(root):
        raise ValueError(f"Unsafe cleanup junction: {path}")
    return path


def compact_gui(root=ROOT, *, apply=False, skip_incomplete=False):
    root = Path(root).resolve()
    archive = root / "artifacts/preserved_gui"
    result = {"jobs": 0, "files": 0, "unique_bytes": 0, "removed_jobs": 0, "retained_incomplete": []}
    folders, candidates, objects, records = [], [], {}, []
    for relative in ("artifacts/gui", "artifacts/gui-free-search"):
        base = root / relative
        if base.is_dir():
            candidates.extend(folder for folder in sorted(base.iterdir())
                              if folder.is_dir() and JOB.fullmatch(folder.name))

    def read_job(folder):
        confined(root, folder)
        job_path = folder / "job.json"
        if not job_path.is_file():
            if skip_incomplete:
                return folder, None, {}
            raise ValueError(f"Job metadata missing: {folder}")
        confined(root, job_path)
        job = compact_job_metadata(json.loads(job_path.read_text(encoding="utf-8")))
        record = {"folder": folder.relative_to(root).as_posix(), "job": job, "files": {}}
        retained = {}
        for name in sorted(KEEP):
            path = folder / name
            if not path.is_file():
                continue
            confined(root, path)
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            target = archive / "objects" / (digest + path.suffix)
            record["files"][name] = target.relative_to(root).as_posix()
            retained[target] = path, digest, len(data)
        return folder, record, retained

    with ThreadPoolExecutor(max_workers=16) as workers:
        for folder, record, retained in workers.map(read_job, candidates):
            if record is None:
                result['retained_incomplete'].append(folder.relative_to(root).as_posix())
                continue
            objects.update(retained)
            records.append(record)
            folders.append(folder)
            result["files"] += len(record['files'])
            result["jobs"] += 1
            if result["jobs"] % 1000 == 0:
                print(f"Preserved inventory: {result['jobs']} GUI jobs", flush=True)
    result["unique_bytes"] = sum(row[2] for row in objects.values())
    if not apply:
        return result
    archive.mkdir(parents=True, exist_ok=True)
    manifest = archive / "jobs.jsonl.gz"
    if manifest.exists() or manifest.with_suffix(".xz").exists():
        raise ValueError("Existing GUI preservation manifest; do not overwrite it")
    for target, (source, digest, _) in objects.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(source, target)
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Preserved bytes differ: {source}")
    temporary = manifest.with_suffix(".pending")
    with gzip.open(temporary, "wt", encoding="utf-8", compresslevel=9) as stream:
        for record in records:
            stream.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    with gzip.open(temporary, "rt", encoding="utf-8") as stream:
        assert sum(1 for _ in stream) == len(records)
    temporary.replace(manifest)
    (archive / "README.md").write_text(
        "# Preserved GUI uploads, templates and results\n\n"
        "`objects/` contains the unchanged unique PNG/SVG/text files, named by SHA-256.\n"
        "`jobs.jsonl.gz` maps every original job and filename to its retained object\n"
        "and contains its complete job metadata (including descriptions and seeds).\n"
        "Only generated search histories, intermediate outputs and diagnostics were discarded.\n"
        "These objects are user data and must never be removed by automatic retention.\n",
        encoding="utf-8")
    # Recheck each protected source immediately before removing its run.
    for folder, record in zip(folders, records):
        for name, target_name in record["files"].items():
            target = root / target_name
            if hashlib.sha256((folder / name).read_bytes()).digest() != hashlib.sha256(target.read_bytes()).digest():
                raise ValueError(f"Source changed during cleanup: {folder / name}")
        confined(root, folder)
        shutil.rmtree(folder)
        result["removed_jobs"] += 1
        if result["removed_jobs"] % 1000 == 0:
            print(f"Removed obsolete GUI jobs: {result['removed_jobs']}", flush=True)
    return result


def preserved_object(path, archive):
    if path.is_file():
        data = path.read_bytes()
    else:
        with tarfile.open(archive / 'objects.tar.xz', 'r:xz') as bundle:
            member = bundle.getmember(path.name)
            if not member.isfile():
                raise ValueError('Invalid preserved object')
            data = bundle.extractfile(member).read()
    if hashlib.sha256(data).hexdigest() != path.stem:
        raise ValueError('Preserved object hash mismatch')
    return data


def pack_preserved_objects(root=ROOT):
    """Explicit lossless repack, never an automatic user-data eviction."""
    archive = Path(root).resolve() / 'artifacts/preserved_gui'
    source = archive / 'objects'
    files = list(source.iterdir()) if source.exists() else []
    if any(not p.is_file() or p.is_symlink() for p in files):
        raise ValueError('Unexpected preserved object entry')
    target = archive / 'objects.tar.xz'
    if not target.exists():
        temporary = target.with_suffix('.xz.tmp')
        with tarfile.open(temporary, 'w:xz') as bundle:
            for path in files:
                if hashlib.sha256(path.read_bytes()).hexdigest() != path.stem:
                    raise ValueError('Preserved object hash mismatch')
                bundle.add(path, arcname=path.name, recursive=False)
        temporary.replace(target)
    # Verify every stored object, and every remaining source, before any removal.
    with tarfile.open(target, 'r:xz') as bundle:
        objects = {}
        for member in bundle:
            if not member.isfile() or Path(member.name).name != member.name:
                raise ValueError('Invalid preserved archive member')
            data = bundle.extractfile(member).read()
            if hashlib.sha256(data).hexdigest() != Path(member.name).stem:
                raise ValueError('Preserved archive hash mismatch')
            objects[member.name] = hashlib.sha256(data).digest()
    for path in files:
        if objects.get(path.name) != hashlib.sha256(path.read_bytes()).digest():
            raise ValueError('Protected file changed during repack')
    for path in files:
        path.unlink()
    if source.exists():
        source.rmdir()
    return {'verified_objects': len(objects), 'archive_bytes': target.stat().st_size}


def restore_gui_job(job_id, root=ROOT):
    """Restore an archived job explicitly; never restart its former workers."""
    from src.iCCModules.imageCompositeConverterStorage import ensure_capacity
    if not JOB.fullmatch(job_id):
        raise ValueError('Invalid job ID')
    root = Path(root).resolve()
    archive = root / 'artifacts/preserved_gui'
    record = None
    manifest = archive / 'jobs.jsonl.xz'
    opener = lzma.open if manifest.exists() else gzip.open
    manifest = manifest if manifest.exists() else archive / 'jobs.jsonl.gz'
    with opener(manifest, 'rt', encoding='utf-8') as stream:
        for line in stream:
            candidate = json.loads(line)
            if candidate['folder'].rsplit('/', 1)[-1] == job_id:
                record = candidate
                break
    if record is None:
        raise ValueError('Archived job not found')
    destination = root / 'artifacts/gui' / job_id
    if destination.exists():
        raise ValueError('Destination job already exists')
    files = {}
    for name, source in record['files'].items():
        if name not in KEEP:
            raise ValueError('Invalid preserved filename')
        path = (root / source).resolve()
        if not path.is_relative_to(archive / 'objects'):
            raise ValueError('Preserved object outside archive')
        data = preserved_object(path, archive)
        files[name] = data
    job = dict(record['job'])
    if job.get('status') == 'running':
        job.update(status='interrupted', message='Aus Sicherung wiederhergestellt; kein Lauf gestartet.')
    if isinstance(job.get('seed_retry'), dict):
        job['seed_retry'] = dict(job['seed_retry'], active=False)
    metadata = json.dumps(job, ensure_ascii=False).encode('utf-8')
    ensure_capacity(destination.parent, additional=sum(map(len, files.values())) + len(metadata))
    destination.mkdir(parents=True)
    for name, data in files.items():
        (destination / name).write_bytes(data)
    (destination / 'job.json').write_bytes(metadata)
    return str(destination)


def finish_gui_removal(root=ROOT):
    """Resume an interrupted deletion using the verified preservation manifest."""
    root = Path(root).resolve()
    archive = root / 'artifacts/preserved_gui'
    manifest = archive / 'jobs.jsonl.xz'
    opener = lzma.open if manifest.exists() else gzip.open
    manifest = manifest if manifest.exists() else archive / 'jobs.jsonl.gz'
    with opener(manifest, 'rt', encoding='utf-8') as stream:
        records = [json.loads(line) for line in stream]

    @lru_cache(maxsize=100000)
    def verified_object(name):
        path = (root / name).resolve()
        if not path.is_relative_to(archive / 'objects'):
            raise ValueError('Preserved object outside archive')
        digest = hashlib.sha256(preserved_object(path, archive)).hexdigest()
        if digest != path.stem:
            raise ValueError('Preserved object hash mismatch')
        return digest

    def remove(record):
        relative = Path(record['folder'])
        if relative.parts[:2] not in {('artifacts', 'gui'), ('artifacts', 'gui-free-search')} or len(relative.parts) != 3 or not JOB.fullmatch(relative.name):
            raise ValueError('Invalid archived folder')
        folder = root / relative
        if not folder.exists():
            return 0
        confined(root, folder)
        job_path = folder / 'job.json'
        if job_path.is_file() and compact_job_metadata(json.loads(job_path.read_text(encoding='utf-8'))) != record['job']:
            raise ValueError(f'Job metadata changed during cleanup: {folder}')
        for name, source in record['files'].items():
            if name not in KEEP:
                raise ValueError('Invalid archived filename')
            digest = verified_object(source)
            path = folder / name
            if path.exists():
                confined(root, path)
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise ValueError(f'Protected file changed: {path}')
        shutil.rmtree(folder)
        return 1

    removed = 0
    with ThreadPoolExecutor(max_workers=16) as workers:
        for index, count in enumerate(workers.map(remove, records), 1):
            removed += count
            if index % 2000 == 0:
                print(f'Checked archived GUI jobs: {index}; removed this invocation: {removed}', flush=True)
    return {'archived_jobs': len(records), 'removed_this_invocation': removed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--skip-incomplete", action="store_true", help="Leave folders without job metadata untouched and list them.")
    parser.add_argument('--restore-job', help='Restore the retained inputs/template/result of one archived job ID.')
    parser.add_argument('--finish-removal', action='store_true', help='Resume deletion after a verified jobs manifest was published.')
    args = parser.parse_args()
    if args.finish_removal:
        if args.apply or args.restore_job:
            parser.error('--finish-removal cannot be combined with apply/restore')
        print(json.dumps(finish_gui_removal(), indent=2))
    elif args.restore_job:
        if args.apply:
            parser.error('--apply and --restore-job cannot be combined')
        print(restore_gui_job(args.restore_job))
    else:
        print(json.dumps(compact_gui(apply=args.apply, skip_incomplete=args.skip_incomplete), indent=2))


if __name__ == "__main__":
    main()
