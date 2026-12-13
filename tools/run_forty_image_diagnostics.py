"""Explicitly user-started, isolated GUI/template or CLI diagnostics for 40 cases.

Without --execute this only lists the plan. No runtime imports at module scope.
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/'docs/diagnostics_40_2026-12-13/manifest.json'
sys.path.insert(0, str(ROOT))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str)+'\n', encoding='utf-8')


def quality_outcome(comparison):
    """Require both independent renderer results; never trust a GUI message."""
    from src.imageConverterQualityStatus import renderer_status
    if not isinstance(comparison, dict) or not comparison.get('cases'):
        return 'unverified'
    outputs = comparison['cases'][1:]
    if not outputs:
        return 'no_export'
    incomplete = False
    for output in outputs:
        status = renderer_status(output.get('renderers') or {})
        if status == 'unverified':
            incomplete = True
            continue
        if status == 'passed':
            return 'passed'
    return 'unverified' if incomplete else 'failed'


def review_saved_run(folder):
    """Read existing measurements only; keep the original run files intact."""
    summary = read(folder/'summary.json')
    records = []
    for original in summary['records']:
        record = dict(original)
        path = folder/record['case']/'quality-comparison.json'
        try:
            comparison = read(path) if path.is_file() else None
            record['quality_status'] = quality_outcome(comparison)
            record['historical_export_pass'] = original.get('export_pass')
            record['export_pass'] = record['quality_status'] == 'passed'
            outputs = (comparison or {}).get('cases', [])[1:]
            record['export_failures'] = [{name: value.get('failures', [])
                for name, value in output.get('renderers', {}).items()} for output in outputs]
            record['description_errors'] = sorted({value['description_error'] for output in outputs
                for value in output.get('renderers', {}).values() if value.get('description_error')})
        except (OSError, ValueError, KeyError, TypeError) as exc:
            record.update(quality_status='unverified', export_pass=False, review_error=str(exc))
        records.append(record)
    result = dict(source=str(folder), remaining=summary.get('remaining'), records=records,
        measurements_completed=sum(r['status'] == 'completed' for r in records),
        quality_passed=sum(r['quality_status'] == 'passed' for r in records),
        quality_failed=sum(r['quality_status'] == 'failed' for r in records),
        quality_unverified=sum(r['quality_status'] not in {'passed', 'failed'} for r in records),
        full_semantic_certification=False)
    write(folder/'review.json', result)
    return result


def validate(manifest, case):
    from tools.run_catalog_conversion import reserved_inputs
    names, hashes = reserved_inputs(ROOT)
    if case['filename'].casefold() in names or case['image_sha256'] in hashes:
        raise ValueError('Reserved case: '+case['id'])
    pairs = [(case['frozen_image'], case['image_sha256']),
             (case['frozen_svg'], case['selected']['svg_sha256']),
             (case['description_path'], case['description_sha256'])]
    pairs += [(d['frozen'], d['sha256']) for d in manifest['description_tables']]
    pairs += list(manifest['runtime_sha256'].items())
    for path, digest in pairs:
        target = (ROOT/path).resolve()
        target.relative_to(ROOT)
        if not target.is_file() or sha(target) != digest:
            raise ValueError('Frozen input/runtime changed: '+path)
    current = {p.relative_to(ROOT).as_posix() for p in (ROOT/'src').rglob('*.py')}
    if current != set(manifest['runtime_sha256']):
        raise ValueError('Runtime file inventory changed')


def compilation(description):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    from src.imageConverterDraftSearch import declared_program
    result = {}
    try:
        result['assertions'] = description_assertions(description)
        result['program'] = declared_program(description)
    except (ValueError, TypeError) as exc:
        result['error'] = str(exc)
    return result


def worker(manifest, case, lane, destination):
    """Runs only in a supervised child after the user's explicit start."""
    from unittest.mock import patch
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_similarity_description
    validate(manifest, case)
    started = time.monotonic()
    description = (ROOT/case['description_path']).read_text(encoding='utf-8')
    mapping = {}
    # The first frozen catalogue has priority, matching the catalogue source.
    for table in reversed(manifest['description_tables']):
        mapping.update(loadDescriptionMappingImpl(str(ROOT/table['frozen']),
            get_base_name_from_file_fn=getBaseNameFromFileImpl))
    resolved, resolution_error = description, None
    try:
        resolved = resolve_similarity_description(description, mapping,
            base_name=getBaseNameFromFileImpl).text
    except ValueError as exc:
        resolution_error = str(exc)
    write(destination/'compilation.json', dict(original=description, resolved=resolved,
        resolution_error=resolution_error, original_compilation=compilation(description),
        resolved_compilation=compilation(resolved)))
    (destination/'description.txt').write_text(description, encoding='utf-8')
    outputs = []
    status = dict(lane=lane, case=case['id'], source_sha256=case['image_sha256'],
                  description_sha256=case['description_sha256'], runtime=manifest['runtime_sha256'])
    if lane == 'gui-template':
        from src import imageConverterGui as gui
        # A neutral upload name prevents implicit project/sample lookup. The
        # exact catalogue description and explicit frozen SVG are still used.
        with patch.object(gui, 'catalog_descriptions', return_value=mapping):
            manager = gui.Jobs(destination/'jobs')
            manager.project_directory = destination/'isolated-project'
            manager._persist_description = lambda job: None
            try:
                upload = manager.upload('DIAGNOSTIC_UPLOAD'+Path(case['filename']).suffix,
                                        (ROOT/case['frozen_image']).read_bytes())
                manager.attach_sample(upload['id'], 'frozen-template.svg',
                                      (ROOT/case['frozen_svg']).read_bytes())
                launched = manager.start(upload['id'], description, 'normal', seed=42, use_current_svg=True)
                manager.threads[-1].join(timeout=240)
                snapshot = manager.snapshot(launched['id'])
                status['gui'] = snapshot
                write(destination/'gui.json', snapshot)
                if snapshot['status'] not in {'done', 'error', 'cancelled'}:
                    raise RuntimeError('GUI worker has no terminal state')
                export = manager.export_file(launched['id'])
                if export is not None:
                    outputs.append(export)
            finally:
                manager.close()
    else:
        inputs = destination/'input'
        inputs.mkdir()
        shutil.copyfile(ROOT/case['frozen_image'], inputs/case['filename'])
        # Exact image-specific text wins; the rest of the frozen table remains
        # available for production reference resolution.
        table_path = destination/'descriptions.csv'
        stem = Path(case['filename']).stem
        mapping = {k: v for k, v in mapping.items() if k.casefold() != stem.casefold()}
        mapping[stem] = description
        with table_path.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Wurzelform', 'Beschreibung'])
            writer.writerows(mapping.items())
        command = [sys.executable, '-u', '-m', 'src.imageCompositeConverter', str(inputs),
            '--descriptions-path', str(table_path), '--output-dir', str(destination/'output'),
            '--start', Path(case['filename']).stem, '--end', Path(case['filename']).stem,
            '--execution-mode', 'semantic-only', '--deterministic-order',
            '--search-mode', 'portfolio', '--search-seed', '42', '--search-policy', 'fixed',
            '--search-seconds', '120', '--search-max-seconds', '120', '--search-min-seconds', '0',
            '--search-budget', '4096', '--form-history', 'fixed',
            '--form-memory', str(destination/'form-history.sqlite3')]
        write(destination/'command.json', command)
        # Parent owns the complete process-tree timeout, including this child.
        status['cli_returncode'] = subprocess.call(command, cwd=ROOT)
        outputs += sorted((destination/'output/converted_svgs').glob('*.svg'))
        outputs += sorted((destination/'output/converted_svg_failed').glob('*.svg'))
    write(destination/'worker-state.json', status)
    # Compare the initial candidate and actual export with the same independent
    # renderers and unchanged gates. This does not create an oracle annotation.
    import cv2
    from tools.run_plan_b_variations import measure_quality, render
    from tools.evaluate_svg_text_baseline import render_librsvg
    image = cv2.imread(str(ROOT/case['frozen_image']))
    if image is None:
        raise ValueError('Source decoding failed')
    quality = []
    for path in [ROOT/case['frozen_svg'], *outputs]:
        svg = path.read_text(encoding='utf-8-sig')
        measurements = {}
        for name, renderer in (('mupdf', render), ('librsvg', render_librsvg)):
            try:
                measurements[name] = measure_quality(image, svg, render_fn=renderer, description=resolved)
            except Exception as exc:
                measurements[name] = dict(error=str(exc), satisfactory=False)
        quality.append(dict(path=str(path), sha256=sha(path), renderers=measurements))
    write(destination/'quality-comparison.json', dict(cases=quality,
        initial_is_valid=all(m.get('satisfactory') for m in quality[0]['renderers'].values()),
        complete_semantic_certification=False, elapsed_seconds=time.monotonic()-started,
        limitation='Runtime assertions and raster gates only; no independent per-object human oracle.'))


def stop_tree(process):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                       capture_output=True, timeout=10, check=False)
    else:
        import signal
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lane', choices=('gui-template', 'cli'), nargs='?', default='gui-template')
    parser.add_argument('--case', action='append', default=[])
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--review', type=Path, help='Only re-read a saved run; never start conversions')
    parser.add_argument('--worker', help=argparse.SUPPRESS)
    parser.add_argument('--destination', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.review:
        result = review_saved_run(args.review.resolve())
        print(f'Measurements completed: {result["measurements_completed"]}; '
              f'quality passed: {result["quality_passed"]}; failed: {result["quality_failed"]}; '
              f'unverified/no export: {result["quality_unverified"]}')
        return 0
    manifest = read(MANIFEST)
    cases = [c for c in manifest['cases'] if not args.case or c['id'] in args.case]
    unknown = set(args.case)-{c['id'] for c in cases}
    if unknown:
        parser.error('Unknown case: '+', '.join(sorted(unknown)))
    if args.worker:
        if not args.execute:
            parser.error('--execute required')
        case = next(c for c in manifest['cases'] if c['id'] == args.worker)
        worker(manifest, case, args.lane, args.destination)
        return 0
    if args.list or not args.execute:
        for case in cases:
            print(case['id'], case['class_id'], case['cause_status'])
        print(f'{len(cases)} cases; lane={args.lane}; not started.')
        return 0
    run = ROOT/'.tmp/diagnostics-40'/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(MANIFEST, run/'manifest.json')
    write(run/'protocol.json', dict(lane=args.lane, seed=42, per_case_wall_seconds=300,
        gui_profile='normal', cli_seconds=120, cli_renderings=4096,
        manifest_sha256=sha(MANIFEST), cases=[c['id'] for c in cases],
        python=sys.version, executable=sys.executable, platform=platform.platform()))
    records = []
    print('Reports: '+str(run), flush=True)
    for index, case in enumerate(cases, 1):
        began = time.monotonic()
        destination = run/case['id']
        destination.mkdir()
        record = dict(case=case['id'], filename=case['filename'], lane=args.lane)
        process = None
        print(f'[{index}/{len(cases)}] {case["filename"]}', flush=True)
        try:
            validate(manifest, case)
            command = [sys.executable, '-u', str(Path(__file__).resolve()), args.lane,
                '--execute', '--worker', case['id'], '--destination', str(destination)]
            environment = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8',
                               ICC_CONVERSION_TIMEOUT_SEC='135')
            with (destination/'console.log').open('wb') as log:
                process = subprocess.Popen(command, cwd=ROOT, env=environment,
                    stdout=log, stderr=subprocess.STDOUT,
                    **({'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt'
                       else {'start_new_session': True}))
                try:
                    # Keep twenty seconds for stopping the tree and writing
                    # reports inside the five-minute total case allowance.
                    record['returncode'] = process.wait(timeout=max(.01, 280-(time.monotonic()-began)))
                    record['status'] = 'completed' if record['returncode'] == 0 else 'blocked_or_error'
                except subprocess.TimeoutExpired:
                    stop_tree(process)
                    record.update(status='blocked_timeout', returncode=124)
        except KeyboardInterrupt:
            if process is not None and process.poll() is None:
                stop_tree(process)
            record.update(status='user_cancelled', returncode=130)
            raise
        except Exception as exc:
            record.update(status='blocked_or_error', error=str(exc))
        finally:
            record['elapsed_seconds'] = round(time.monotonic()-began, 3)
            try:
                quality_file = destination/'quality-comparison.json'
                if quality_file.is_file():
                    comparison = read(quality_file)
                    record['quality_status'] = quality_outcome(comparison)
                    record['initial_pass'] = comparison['initial_is_valid']
                    record['export_pass'] = record['quality_status'] == 'passed'
                    record['exports'] = len(comparison['cases'])-1
                gui_file = destination/'gui.json'
                if gui_file.is_file():
                    gui_state = read(gui_file)
                    record['gui_status'] = gui_state.get('status')
                    record['gui_message'] = gui_state.get('message')
            except (ValueError, OSError, KeyError, TypeError) as exc:
                # A killed writer can leave a partial report. Preserve the
                # original timeout/error and continue with the other cases.
                record['error'] = 'Incomplete worker report: '+str(exc)
                if record['status'] == 'completed':
                    record['status'] = 'blocked_or_error'
            record.setdefault('quality_status', 'unverified')
            write(destination/'run-status.json', record)
            records.append(record)
            write(run/'summary.json', dict(records=records, remaining=len(cases)-len(records)))
            fields = ('case', 'filename', 'lane', 'status', 'elapsed_seconds', 'returncode',
                      'quality_status', 'initial_pass', 'export_pass', 'exports', 'gui_status', 'gui_message', 'error')
            with (run/'summary.csv').open('w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(records)
        print('  measurement='+record['status']+'; quality='+record['quality_status'], flush=True)
    passed = sum(r['quality_status'] == 'passed' for r in records)
    print(f'Finished. Quality passed: {passed}/{len(records)}. Reports: {run}', flush=True)
    if any(r['status'] != 'completed' for r in records):
        return 1
    return 0 if passed == len(records) else 2


if __name__ == '__main__':
    raise SystemExit(main())
