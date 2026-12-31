"""CONVERSION-BASELINE-01: real cold GUI/CLI evidence, Actions only.

The frozen reserve is never executed. Negative quality results are measurements;
missing pairs, timeouts, changed sources/runtime or inaccessible renderers fail
the measurement. Runtime and geometry/gate thresholds are never changed here.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from unittest.mock import patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/'artifacts/evaluation/conversion_baseline_v1/manifest.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def actions_only():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Tests, conversions, renderings and benchmarks run on GitHub Actions only')


def executable_cases(manifest, shard=None):
    return [c for c in manifest['cases'] if c['split'] != 'reserved'
            and (shard is None or c['shard'] == shard)]


def require_executable(case):
    if case['split'] not in {'development', 'regression'} or not case['paths']:
        raise ValueError('Reserved family cannot be compiled, fitted or converted')


def validate_manifest(manifest, root=ROOT, *, check_runtime=True):
    if manifest['schema'] != 'conversion-baseline-v1' or manifest['repeats'] != 3:
        raise ValueError('Unknown or incomplete protocol')
    if len({c['name'] for c in manifest['cases']}) != len(manifest['cases']):
        raise ValueError('Duplicate case')
    families = manifest['families']
    for split in ('development', 'reserved'):
        if len([f for f in families if f['split'] == split]) < 3:
            raise ValueError('At least three entire families per split required')
    seen = {}
    for family in families:
        if not family['members'] or (family['split'] == 'reserved' and family['converter_trials'] != 0):
            raise ValueError('Missing members or released reserve')
        for member in family['members']:
            if member['path'] in seen or (member['sha256'] in seen and seen[member['sha256']] != family['split']):
                raise ValueError('Family leakage or byte-identical renamed input')
            seen[member['path']] = seen[member['sha256']] = family['split']
            if sha(root/member['path']) != member['sha256']:
                raise ValueError('Changed family source')
    reserved_paths = {m['path'] for f in families if f['split'] == 'reserved' for m in f['members']}
    for case in manifest['cases']:
        if sha(root/case['path']) != case['sha256']:
            raise ValueError('Changed case source: '+case['name'])
        if case['split'] == 'reserved':
            if case['paths'] or case['shard'] is not None:
                raise ValueError('Reserve entered execution inventory')
        elif (case['path'] in reserved_paths or seen.get(case['sha256']) == 'reserved'
              or not case['paths'] or case['shard'] not in range(manifest['shards'])):
            raise ValueError('Reserve leakage or invalid shard')
        if case['expected']:
            for region in case['expected']['regions']:
                x0, y0, x1, y1 = region['box']
                if not 0 <= x0 < x1 <= 1 or not 0 <= y0 < y1 <= 1:
                    raise ValueError('Invalid frozen region')
    from tools.evaluation_metadata import ensure_file
    ensure_file(manifest['descriptions'], root=root)
    if sha(root/manifest['descriptions']) != manifest['descriptions_sha256']:
        raise ValueError('Changed frozen description table')
    if check_runtime:
        actual = {p.relative_to(root).as_posix(): sha(p) for p in (root/'src').rglob('*.py')}
        if actual != manifest['runtime_sha256']:
            raise ValueError('Runtime differs from the frozen pre-development baseline')


def journal(path):
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def description_mapping(manifest):
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    return loadDescriptionMappingImpl(str(ROOT/manifest['descriptions']),
                                      get_base_name_from_file_fn=getBaseNameFromFileImpl)


def resolve_case(case, mapping):
    require_executable(case)
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection, _collect_description_fragments
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_similarity_description
    filename = Path(case['path']).name
    base = getBaseNameFromFileImpl(filename)
    try:
        text, _ = Reflection(mapping).parseDescription(base, filename)
    except ValueError:
        # A rejected description is an input finding, not a reason to drop its
        # measurement. Preserve exactly the text production tries to validate.
        fragments = _collect_description_fragments(mapping, base, filename)
        text = ' '.join(f['text'] for f in fragments)
        try:
            text = resolve_similarity_description(text, mapping, base_name=getBaseNameFromFileImpl).text
        except ValueError:
            pass  # Keep the unresolved input; real entry points report rejection.
    if not text:
        raise ValueError('Missing resolved description: '+case['name'])
    return text


def compile_diagnostic(description, case):
    require_executable(case)
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    from src.imageConverterDraftSearch import declared_program
    from src.iCCModules.imageCompositeConverterSceneProgram import scene_program
    result = dict(assertions=None, declared_program=None, scene_program=None, error=None)
    try:
        result.update(assertions=description_assertions(description),
                      declared_program=declared_program(description), scene_program=scene_program(description))
    except ValueError as exc:
        result['error'] = str(exc)
    actual = dict((result['assertions'] or {}).get('objects', {}))
    actual['line'] = actual.get('line', 0)+actual.pop('diagonal', 0)
    actual = {k: v for k, v in actual.items() if v}
    result['parsed_inventory'] = actual
    expected = case.get('expected')
    result['inventory_matches_annotation'] = (actual == expected['inventory'] if expected else None)
    result['expected_relations'] = expected['relations'] if expected else None
    result['relation_coverage'] = 'unverified: contracts use different vocabularies; no automatic equivalence claim'
    return result


def gui_worker(case, manifest, destination):
    actions_only()
    require_executable(case)
    from src import imageConverterGui as gui
    mapping = description_mapping(manifest)
    description = (destination/'description.txt').read_text(encoding='utf-8')
    # Observe native cancellation without changing its implementation or budgets.
    stops = []
    stop = observe_native_stop(gui.stop_process_tree, stops, time.monotonic())
    with patch.object(gui, 'catalog_descriptions', return_value=mapping), \
            patch.object(gui, 'stop_process_tree', side_effect=stop):
        manager = gui.Jobs(destination/'jobs')
        manager.project_directory = destination/'project'
        try:
            upload = manager.upload('BASELINE_SOURCE.jpg', (ROOT/case['path']).read_bytes())
            try:
                started = manager.start(upload['id'], description, manifest['budgets']['gui_profile'],
                                        seed=manifest['seed'], use_current_svg=False)
            except (gui.RequestError, ValueError) as exc:
                write(destination/'gui.json', dict(status='request_rejected',
                    entrypoint_rejection=str(exc), exception_type=type(exc).__name__))
                return
            manager.threads[-1].join(timeout=manifest['budgets']['process_timeout_seconds']-10)
            result = manager.snapshot(started['id'])
            result['baseline_native_process_stops'] = stops
            write(destination/'gui.json', result)
            if result['status'] not in {'done', 'error'}:
                raise RuntimeError('GUI worker did not finish')
            if result.get('starting_svg_count', 0):
                raise RuntimeError('Cold GUI baseline unexpectedly reused a reference SVG')
        finally:
            manager.close()


def observe_native_stop(native_stop, observations, started):
    def observed(process):
        running = process.poll() is None
        try:
            return native_stop(process)
        finally:
            observations.append(dict(pid=process.pid, command=process.args,
                was_running=running, returncode=process.poll(),
                observed_seconds=time.monotonic()-started))
    return observed


def witnessed_gui_model_deadline(path, gui, events, drafts):
    """A native GUI kill can prevent the model worker's terminal journal flush.

    Do not fabricate that event or a complete rendering count. Require the
    observed native process-tree stop, actual model renders, completed draft
    report and terminal GUI time-limit state instead of just a log phrase.
    """
    return bool(path == 'gui' and gui and gui.get('status') == 'done'
        and gui.get('search_stop_reason') == 'time_limit' and drafts
        and any(e.get('event') == 'candidate_rendered' for e in events)
        and any(s.get('was_running') is True and s.get('returncode') not in (None, 0)
            and 'src.imageCompositeConverter' in s.get('command', [])
            for s in gui.get('baseline_native_process_stops', [])))


def stop_process(process):
    if os.name == 'nt':
        subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], capture_output=True, check=False)
    else:
        import signal
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=10)


def observe_exports(destination, started, seen, exports):
    candidates = list((destination/'output/converted_svgs').glob('*.svg'))
    candidates += list((destination/'jobs').glob('*/result.svg'))
    for path in candidates:
        try:
            content = path.read_bytes()
            ET.fromstring(content)  # Never snapshot a partially written export.
            identity = hashlib.sha256(content).hexdigest()
        except (OSError, ET.ParseError):
            continue
        if identity in seen:
            continue
        if len(seen) >= 64:
            raise RuntimeError('Export observation overflow; first-success evidence incomplete')
        seen.add(identity)
        snapshot = destination/'observed-exports'/f'{len(seen):03}.svg'
        snapshot.parent.mkdir(exist_ok=True)
        snapshot.write_bytes(content)
        exports.append(dict(path=str(snapshot.relative_to(destination)), sha256=identity,
                            observed_seconds=time.monotonic()-started))


def certify(source, svg, description, expected):
    import cv2
    import numpy as np
    from tools.run_plan_b_variations import measure_quality, render
    from tools.evaluate_svg_text_baseline import render_librsvg
    from tools.check_conversion_baseline_scene import check
    image = cv2.imread(str(source))
    if image is None:
        raise ValueError('Source decoder failed')
    h, w = image.shape[:2]
    native = check(svg, (w, h), expected)
    # Fixed existing gates; no annotation-specific threshold changes.
    metrics = {name: measure_quality(image, svg, render_fn=renderer, description=description)
               for name, renderer in (('mupdf', render), ('librsvg', render_librsvg))}
    regions = {}
    for name, renderer in (('mupdf', render), ('librsvg', render_librsvg)):
        output = renderer(svg, w, h)
        error = np.square(image.astype(float)-output.astype(float)).mean(axis=2)/255**2
        regions[name] = {r['name']: float(error[int(r['box'][1]*h):max(int(r['box'][1]*h)+1, math.ceil(r['box'][3]*h)),
            int(r['box'][0]*w):max(int(r['box'][0]*w)+1, math.ceil(r['box'][2]*w))].mean())
            for r in (expected or {}).get('regions', [])}
    runtime_raster_pass = all(m['satisfactory'] for m in metrics.values())
    return dict(native=native, metrics=metrics, regional_normalized_mse=regions,
                runtime_raster_pass=runtime_raster_pass,
                complete_pass=runtime_raster_pass and native['passed'])


def earliest_failure(compilation, certification, *, exported, timed_out, budget_stopped):
    if compilation.get('error') or compilation.get('inventory_matches_annotation') is False:
        return 'text_inventory'
    native = (certification or {}).get('native', {})
    if native.get('relations') and not all(native['relations'].values()):
        return 'relations'
    if not exported:
        return 'budget' if timed_out or budget_stopped else 'no_export_or_unsupported_start'
    if native.get('status') == 'failed':
        return 'exported_geometry'
    if certification and not certification['runtime_raster_pass']:
        failures = [f for m in certification['metrics'].values() for f in m['failures']]
        return 'final_description_check' if 'description_mismatch' in failures else 'optimization_or_raster_detail'
    if native.get('status') == 'unverified':
        return 'annotation_or_oracle_gap'
    return 'passed'


def run_case(case, path, repeat, destination, manifest, mapping):
    actions_only()
    require_executable(case)
    if path not in case['paths']:
        raise ValueError('Unscheduled execution path')
    began = time.monotonic()
    destination.mkdir(parents=True, exist_ok=False)
    description = resolve_case(case, mapping)
    compilation = compile_diagnostic(description, case)
    (destination/'description.txt').write_text(description, encoding='utf-8')
    b = manifest['budgets']
    if path == 'cli':
        inputs = destination/'input'
        inputs.mkdir()
        shutil.copyfile(ROOT/case['path'], inputs/'UPLOAD.jpg')
        table = destination/'description.csv'
        with table.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Wurzelform', 'Beschreibung'])
            writer.writerow(['UPLOAD', description])
        command = [sys.executable, '-u', '-m', 'src.imageCompositeConverter', str(inputs),
            '--descriptions-path', str(table), '--output-dir', str(destination/'output'),
            '--start', 'UPLOAD', '--end', 'UPLOAD', '--execution-mode', 'semantic-only',
            '--search-seed', str(manifest['seed']), '--search-seconds', str(b['cli_seconds']),
            '--search-max-seconds', str(b['cli_max_seconds']), '--search-min-seconds', '0',
            '--search-budget', str(b['cli_renderings']), '--form-history', 'fixed',
            '--form-memory', str(destination/'history.sqlite3'), '--log-file', str(destination/'conversion.log')]
    else:
        command = [sys.executable, '-u', '-m', 'tools.evaluate_conversion_baseline',
                   '--gui-worker', case['name'], '--output', str(destination)]
    preparation_seconds = time.monotonic()-began
    started = time.monotonic()
    seen, exports = set(), []
    with (destination/'stdout.log').open('wb') as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
            env=dict(os.environ, PYTHONIOENCODING='utf-8'),
            **({'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}))
        timed_out = False
        try:
            while process.poll() is None:
                observe_exports(destination, started, seen, exports)
                if time.monotonic()-started > b['process_timeout_seconds']:
                    timed_out = True
                    stop_process(process)
                    break
                time.sleep(.2)
        finally:
            if process.poll() is None:
                stop_process(process)
        observe_exports(destination, started, seen, exports)
    conversion_seconds = time.monotonic()-started
    gui = json.loads((destination/'gui.json').read_text(encoding='utf-8')) if (destination/'gui.json').is_file() else None
    folders = list((destination/'jobs').glob('*')) if path == 'gui' else [destination]
    events, drafts, worker_failures = [], [], []
    for folder in folders:
        if not folder.is_dir():
            continue
        events += journal(folder/'output/search/progress.jsonl')
        for name in ('geometric-draft.json',):
            if (folder/name).is_file():
                drafts.append(json.loads((folder/name).read_text(encoding='utf-8')))
        for failure in (folder/'output/reports').glob('*_deadline.json'):
            events.append(dict(event='supervisor_deadline', **json.loads(failure.read_text(encoding='utf-8'))))
        for failure in (folder/'output/reports').glob('batch_failure_summary.csv'):
            with failure.open(encoding='utf-8-sig', newline='') as stream:
                worker_failures += list(csv.DictReader(stream, delimiter=';'))
    contexts = [e for e in events if e.get('event') in {'image_search_context_finished', 'supervisor_deadline'}]
    final = destination/'output/converted_svgs/UPLOAD.svg' if path == 'cli' else next(
        iter((destination/'jobs').glob('*/result.svg')), None)
    certificate_started = time.monotonic()
    certifications = []
    for export in exports:
        result = certify(ROOT/case['path'], (destination/export['path']).read_text(encoding='utf-8'),
                         description, case['expected'])
        certifications.append(dict(**export, **result))
    final_sha = sha(final) if final is not None and final.is_file() else None
    certification = next((r for r in certifications if r['sha256'] == final_sha), None)
    if final_sha is not None and certification is None:
        raise RuntimeError('Export observer missed final SVG')
    certification_seconds = time.monotonic()-certificate_started
    first = [r['observed_seconds']+preparation_seconds for r in certifications if r['complete_pass']]
    budget_stopped = any(e.get('stop_reason') in {'time_limit', 'render_budget'} for e in contexts) or any(
        d.get('stop_reason') == 'time_limit' for d in drafts)
    evidence_errors = []
    rejected_at_entry = bool(gui and gui.get('entrypoint_rejection'))
    native_gui_deadline = not contexts and witnessed_gui_model_deadline(path, gui, events, drafts)
    if not contexts and not rejected_at_entry and not native_gui_deadline:
        evidence_errors.append('missing_search_context')
    if path == 'gui' and (gui is None or gui['status'] not in {'done', 'error', 'request_rejected'}):
        evidence_errors.append('missing_terminal_gui_state')
    for folder in folders:
        if folder.is_dir():
            for report in (folder/'output/reports').glob('*_reference_access.json'):
                if json.loads(report.read_text(encoding='utf-8')).get('blocked_svg_reads'):
                    evidence_errors.append('forbidden_reference_access')
    record = dict(name=case['name'], family=case['family'], split=case['split'], path=path, repeat=repeat,
        source_sha256=case['sha256'], description=description,
        description_sha256=hashlib.sha256(description.encode()).hexdigest(), seed=manifest['seed'],
        compilation=compilation, gui=gui, command=command, returncode=process.returncode,
        process_timeout=timed_out, evidence_errors=evidence_errors,
        preparation_seconds=preparation_seconds, conversion_seconds=conversion_seconds,
        certification_seconds=certification_seconds, total_seconds=time.monotonic()-began,
        first_complete_success_seconds_upper_bound=min(first) if first else None,
        first_success_scope='First observed exported hash retrospectively certified; 0.2s polling upper bound. No estimate for unexported/internal candidates.',
        contexts=contexts, worker_failures=worker_failures,
        observability_gaps=['native_GUI_model_deadline_prevented_terminal_context_flush']
            if native_gui_deadline else [],
        model_outcomes=[e for e in events if e.get('event') == 'model_outcome'],
        draft_reports=[{k: v for k, v in d.items() if k not in {'improvement_history'}} for d in drafts],
        renderings=sum(e.get('event') == 'candidate_rendered' and not e.get('cached', False) for e in events)
                   + sum(d.get('evaluations', 0) for d in drafts),
        rendering_scope='Observed lower bound: initial CLI journal renders plus each separate GUI draft context report. Native cancellation can interrupt terminal context flush; no unobserved renders inferred. Independent certification renders excluded and timed separately.',
        certification=certification, export_history=certifications, exported=final_sha is not None,
        runtime_raster_pass=bool(certification and certification['runtime_raster_pass']),
        complete_pass=bool(certification and certification['complete_pass']),
        budget_stopped=budget_stopped)
    record['earliest_evidenced_failure'] = earliest_failure(compilation, certification,
        exported=record['exported'], timed_out=timed_out, budget_stopped=budget_stopped)
    record['causal_limit'] = 'Earliest observed violation, not an isolated causal proof; absent relations/unsupported starts remain unverified where no witness exists.'
    write(destination/'record.json', record)
    print(json.dumps({k: record[k] for k in ('name', 'path', 'repeat', 'complete_pass',
        'runtime_raster_pass', 'earliest_evidenced_failure', 'total_seconds')}), flush=True)
    return record


def percentile(values, fraction):
    return sorted(values)[max(0, math.ceil(len(values)*fraction)-1)] if values else None


def compare(reports, manifest, *, manifest_digest=None, revision=None):
    import statistics
    expected = {(c['name'], path, repeat) for c in executable_cases(manifest)
                for path in c['paths'] for repeat in range(manifest['repeats'])}
    rows = [row for report in reports for row in report['records']]
    keys = [(r['name'], r['path'], r['repeat']) for r in rows]
    if len(keys) != len(set(keys)) or set(keys) != expected:
        raise ValueError('Missing, duplicate or reserved conversion in paired inventory')
    if len(reports) != manifest['shards'] or {r['shard'] for r in reports} != set(range(manifest['shards'])):
        raise ValueError('Missing or duplicate shard')
    if len({r['revision'] for r in reports}) != 1 or len({r['manifest_sha256'] for r in reports}) != 1:
        raise ValueError('Mixed measurement revisions or manifests')
    if manifest_digest is not None and reports[0]['manifest_sha256'] != manifest_digest:
        raise ValueError('Reports do not match frozen manifest')
    if revision is not None and reports[0]['revision'] != revision:
        raise ValueError('Reports do not match measured checkout')
    by_name = {c['name']: c for c in executable_cases(manifest)}
    descriptions = {}
    for row in rows:
        if (row['split'], row['family']) != (by_name[row['name']]['split'], by_name[row['name']]['family']):
            raise ValueError('Recorded split/family differs from frozen membership')
        if row['source_sha256'] != by_name[row['name']]['sha256'] or row['seed'] != manifest['seed']:
            raise ValueError('Input/seed binding changed')
        if row['name'] in descriptions and descriptions[row['name']] != row['description_sha256']:
            raise ValueError('Paired descriptions differ')
        if hashlib.sha256(row['description'].encode()).hexdigest() != row['description_sha256']:
            raise ValueError('Description fingerprint does not match recorded text')
        descriptions[row['name']] = row['description_sha256']
        if row['process_timeout'] or row['returncode'] != 0 or row['evidence_errors']:
            raise ValueError('Execution error/timeout; measurements retained, protocol incomplete')
        for key in ('preparation_seconds', 'conversion_seconds', 'certification_seconds', 'total_seconds'):
            if not math.isfinite(row[key]) or row[key] < 0:
                raise ValueError('Invalid measured duration')
        certificate = row.get('certification')
        if row['exported'] != bool(certificate):
            raise ValueError('Export has no matching final certificate')
        raster_pass = bool(certificate and all(m['satisfactory'] for m in certificate['metrics'].values())
                           and set(certificate['metrics']) == {'mupdf', 'librsvg'})
        complete = bool(raster_pass and certificate['native']['passed'])
        if row['runtime_raster_pass'] != raster_pass or row['complete_pass'] != complete:
            raise ValueError('Pass flags contradict independent certificates')
        first = row['first_complete_success_seconds_upper_bound']
        if first is not None and (not math.isfinite(first) or first < 0 or
                not any(e['complete_pass'] for e in row.get('export_history', []))):
            raise ValueError('First-success time has no certified exported witness')
    totals = {}
    for split, path in sorted({(r['split'], r['path']) for r in rows}):
        group = [r for r in rows if r['split'] == split and r['path'] == path]
        seconds = [r['total_seconds'] for r in group]
        totals[f'{split}:{path}'] = dict(cases=len({r['name'] for r in group}), measurements=len(group),
            complete_passes=[sum(r['complete_pass'] for r in group if r['repeat'] == n) for n in range(3)],
            runtime_raster_passes=[sum(r['runtime_raster_pass'] for r in group if r['repeat'] == n) for n in range(3)],
            median_seconds=statistics.median(seconds), p95_seconds=percentile(seconds, .95),
            total_seconds_by_repeat=[sum(r['total_seconds'] for r in group if r['repeat'] == n) for n in range(3)],
            failures=dict(Counter(r['earliest_evidenced_failure'] for r in group)),
            missing_export=sum(not r['exported'] for r in group),
            terminal_context_gaps=sum(bool(r.get('observability_gaps')) for r in group),
            first_success_bounds=[dict(name=r['name'], repeat=r['repeat'],
                seconds=r['first_complete_success_seconds_upper_bound']) for r in group])
    return dict(schema='conversion-baseline-result-v1', revision=reports[0]['revision'],
        manifest_sha256=reports[0]['manifest_sha256'], records=rows, totals=totals,
        initialization_seconds=sum(r['initialization_seconds'] for r in reports),
        summed_shard_wall_seconds=sum(r.get('measurement_wall_seconds', 0.) for r in reports),
        reserved_trials=0, measurement_complete=True, quality_improvement_claim=None,
        population_success_estimate=None, annotation_limitations=manifest['annotation_limitations'])


def evaluate(args, manifest):
    actions_only()
    measurement_started = time.monotonic()
    initialization = measurement_started
    validate_manifest(manifest)
    args.output.mkdir(parents=True, exist_ok=False)
    mapping = description_mapping(manifest)
    initialization_seconds = time.monotonic()-initialization
    records = []
    for repeat in range(manifest['repeats']):
        for case in executable_cases(manifest, args.shard):
            paths = case['paths'] if repeat % 2 == 0 else list(reversed(case['paths']))
            for path in paths:
                records.append(run_case(case, path, repeat, args.output/f'repeat-{repeat}'/case['name']/path,
                                        manifest, mapping))
    validate_manifest(manifest)
    report = dict(shard=args.shard, revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'],
        cwd=ROOT, text=True).strip(), manifest_sha256=sha(MANIFEST), records=records,
        initialization_seconds=initialization_seconds,
        measurement_wall_seconds=time.monotonic()-measurement_started,
        platform=platform.platform(), python=sys.version)
    write(args.output/'summary.json', report)
    if any(r['process_timeout'] or r['returncode'] != 0 or r['evidence_errors'] for r in records):
        raise SystemExit('Execution errors: all completed records retained')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--shard', type=int, choices=range(3), default=0)
    parser.add_argument('--gui-worker')
    parser.add_argument('--compare', nargs='+', type=Path)
    args = parser.parse_args()
    args.output = args.output.resolve()
    manifest = json.loads(MANIFEST.read_text(encoding='utf-8'))
    if args.gui_worker:
        case = next(c for c in manifest['cases'] if c['name'] == args.gui_worker)
        gui_worker(case, manifest, args.output)
    elif args.compare:
        revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        result = compare([json.loads(p.read_text(encoding='utf-8')) for p in args.compare], manifest,
                         manifest_digest=sha(MANIFEST), revision=revision)
        write(args.output, result)
        print(json.dumps(result['totals'], ensure_ascii=False, indent=2))
        compact = {k: v for k, v in result.items() if k != 'records'}
        compact['records'] = [{k: v for k, v in row.items() if k in {
            'name', 'family', 'split', 'path', 'repeat', 'source_sha256', 'description_sha256', 'seed',
            'returncode', 'process_timeout', 'evidence_errors', 'preparation_seconds', 'conversion_seconds',
            'certification_seconds', 'total_seconds', 'first_complete_success_seconds_upper_bound',
            'renderings', 'exported', 'runtime_raster_pass', 'complete_pass', 'earliest_evidenced_failure',
            'certification', 'observability_gaps', 'rendering_scope'}} for row in result['records']]
        for row in compact['records']:
            if row.get('certification'):
                row['certification'] = {k: v for k, v in row['certification'].items()
                    if k in {'sha256', 'native', 'metrics', 'regional_normalized_mse'}}
        rows = compact.pop('records')
        print('BASELINE_TOTALS_JSON='+json.dumps(compact, ensure_ascii=False), flush=True)
        for row in rows:
            print('BASELINE_RECORD_JSON='+json.dumps(row, ensure_ascii=False), flush=True)
    else:
        evaluate(args, manifest)


if __name__ == '__main__':
    main()
