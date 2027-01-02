"""Freeze metadata locally; run all conversions and comparisons on Actions only.

The catalogue holdout is stratified, not a random estimate of catalogue coverage.
No runtime tuning is performed using its results. CLI wall time includes imports,
supervision and export; independent certification time is recorded separately.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT/'artifacts/evaluation/adaptive_catalogue_v1/manifest.json'
BASELINE = 'de007f5a29e0d4e8dc29bd74609bb6606f7289fc'
ARMS = ('baseline', 'fixed', 'learned')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def freeze_description_table(directory):
    """Keep all catalogue references, exact bytes and line endings with the study."""
    source = ROOT/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'
    snapshot = directory/'descriptions.xml'
    relative = snapshot.resolve().relative_to(ROOT).as_posix()
    content = source.read_bytes()
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    with snapshot.open('xb') as stream:
        stream.write(content)
    return relative, hashlib.sha256(content).hexdigest()


def freeze(path):
    """Read files only: no imports of fitters, rendering or test execution."""
    previous = json.loads((ROOT/'artifacts/evaluation/adaptive_form_models_v1/manifest.json').read_text())
    inventory = ROOT/'artifacts/catalog_classes/classes.csv'
    with inventory.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream, delimiter=';'))
    by_name = {Path(r['filename']).stem: r for r in rows}
    cases = []
    for case in previous['cases']:
        row = by_name[case['name']]
        cases.append(dict(name=case['name'], family=row['class_id'], split='regression',
                          historical_status=row['status']))
    # All variants in these broad visual families stay outside the holdout,
    # including the old explicit composition. No result-based reselection.
    excluded = {c['family'] for c in cases} | {'reserved'}
    for family in sorted({r['class_id'] for r in rows}-excluded):
        family_rows = [r for r in rows if r['class_id'] == family]
        for passed in (True, False):
            candidates = [r for r in family_rows if (r['status'] == 'pixel_pass') == passed]
            if not candidates:
                continue
            row = min(candidates, key=lambda r: hashlib.sha256(
                ('ap4-frozen-v1:'+r['filename']).encode()).hexdigest())
            cases.append(dict(name=Path(row['filename']).stem, family=family, split='holdout',
                              historical_status=row['status']))
    tracked = subprocess.check_output(['git', 'ls-files', 'artifacts/images_to_convert'],
                                      cwd=ROOT, text=True).splitlines()
    paths = {p.casefold(): p for p in tracked}
    for index, case in enumerate(cases):
        requested = 'artifacts/images_to_convert/'+case['name']+'.jpg'
        source = Path(paths[requested.casefold()])
        case.update(image=source.as_posix(), image_sha256=sha(ROOT/source), shard=index % 3,
                    catalogue_description=by_name[case['name']]['description'])
    descriptions, descriptions_sha256 = freeze_description_table(path.parent)
    write(path, dict(schema='adaptive-catalogue-v1', baseline_commit=BASELINE,
        current_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        scope='stratified real catalogue CLI cross-section; previously exposed inputs, no blind or population claim',
        selection='SHA256(ap4-frozen-v1:filename) minimum per broad family and historical pass/non-pass stratum',
        seconds=20., render_budget=448, seed=42, repeats=3, shards=3,
        descriptions=descriptions, descriptions_sha256=descriptions_sha256,
        inventory_sha256=sha(inventory), excluded_holdout_families=sorted(excluded),
        training_names=[c['name'] for c in cases if c['name'] in
                        {'GE0022', 'GE0037_S', 'GE0039_S', 'GE0039_M', 'GE0039_L'}], cases=cases))


def validate_manifest(manifest):
    cases = manifest['cases']
    if len({c['name'] for c in cases}) != len(cases):
        raise ValueError('Duplicate input')
    regression = {c['family'] for c in cases if c['split'] == 'regression'}
    holdout = {c['family'] for c in cases if c['split'] == 'holdout'}
    if regression & holdout:
        raise ValueError('Family leakage')
    if not set(manifest['training_names']) <= {c['name'] for c in cases if c['split'] == 'regression'}:
        raise ValueError('Training leakage')
    for case in cases:
        if sha(ROOT/case['image']) != case['image_sha256']:
            raise ValueError('Frozen pixels changed: '+case['name'])
    from tools.evaluation_metadata import ensure_file
    ensure_file(manifest['descriptions'], root=ROOT)
    if sha(ROOT/manifest['descriptions']) != manifest['descriptions_sha256']:
        raise ValueError('Frozen catalogue text changed')


def journal(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


def case_description(mapping, filename):
    """Keep invalid frozen input as a failed case instead of losing its shard."""
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    from src.iCCModules.imageCompositeConverterSimilarity import SimilarityReferenceError
    name = getBaseNameFromFileImpl(filename)
    try:
        description, _ = Reflection(mapping).parseDescription(name, filename)
        return description, None
    except SimilarityReferenceError as exc:
        return mapping.get(name, ''), str(exc)


def current_native_constraints(image, svg, render_fn):
    """Apply today's same geometry and line gates to historical/current SVGs."""
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    height, width = image.shape[:2]
    quality = vector_candidate_quality(image, render_fn(svg, width, height), svg)
    return dict(passed=quality['passed'],
        regional_geometry_passed=quality['regional_geometry']['passed'],
        line_structure_passed=quality['line_structure']['passed'],
        line_structure_loss=quality['line_structure']['loss'])


def run_case(case, arm, checkout, destination, memory, manifest):
    import cv2
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from tools.evaluate_svg_text_baseline import render_librsvg
    from tools.run_plan_b_variations import measure_quality

    destination.mkdir(parents=True, exist_ok=False)
    inputs = destination/'input'
    inputs.mkdir()
    filename = Path(case['image']).name
    shutil.copyfile(ROOT/case['image'], inputs/filename)
    output = destination/'output'
    command = [sys.executable, '-u', '-m', 'src.imageCompositeConverter', str(inputs),
        '--descriptions-path', str(ROOT/manifest['descriptions']), '--output-dir', str(output),
        '--start', case['name'], '--end', case['name'], '--execution-mode', 'semantic-only',
        '--search-seed', str(manifest['seed']), '--search-budget', str(manifest['render_budget']),
        '--search-seconds', str(manifest['seconds']), '--search-max-seconds', str(manifest['seconds']),
        '--search-min-seconds', '0', '--log-file', str(destination/'conversion.log')]
    if arm != 'baseline':
        command += ['--form-history', arm, '--form-memory', str(memory)]
    started = time.monotonic()
    timed_out = False
    with (destination/'stdout.log').open('wb') as stream:
        try:
            completed = subprocess.run(command, cwd=checkout, stdout=stream, stderr=subprocess.STDOUT,
                timeout=45, env=dict(os.environ, PYTHONIOENCODING='utf-8'))
            returncode = completed.returncode
        except subprocess.TimeoutExpired:
            returncode, timed_out = None, True
    total_seconds = time.monotonic()-started
    events = journal(output/'search/progress.jsonl')
    contexts = [e for e in events if e.get('event') == 'image_search_context_finished']
    # The supervisor persists a complete counter snapshot when it terminates a
    # worker. Its journal legitimately has no normal context-finished event.
    deadlines = [json.loads(p.read_text(encoding='utf-8'))
                 for p in (output/'reports').glob('*_deadline.json')]
    contexts += deadlines
    failure_table = output/'reports/batch_failure_summary.csv'
    with failure_table.open(encoding='utf-8-sig', newline='') if failure_table.exists() else open(os.devnull) as stream:
        worker_failures = list(csv.DictReader(stream, delimiter=';'))
    renderings = max([e.get('renderings', 0) for e in contexts]+
                     [sum(e.get('event') == 'candidate_rendered' for e in events)])
    search_seconds = max([e.get('elapsed_seconds', 0.) for e in contexts]+[0.])
    comparisons = [e for e in events if e.get('event') == 'form_model_comparison_finished']
    mapping = loadDescriptionMappingImpl(str(ROOT/manifest['descriptions']),
                                        get_base_name_from_file_fn=getBaseNameFromFileImpl)
    description, description_error = case_description(mapping, filename)
    certification_started = time.monotonic()
    quality, independent, semantics, semantic_failure, svg_hash = None, None, False, description_error, None
    native_constraints = {}
    vectors = list((output/'converted_svgs').glob('*.svg'))
    if len(vectors) > 1:
        raise ValueError('Unexpected extra CLI outputs')
    if vectors:
        svg = vectors[0].read_text(encoding='utf-8')
        svg_hash = sha(vectors[0])
        image = cv2.imread(str(ROOT/case['image']))
        quality = measure_quality(image, svg, description=None if description_error else description)
        independent = measure_quality(image, svg, render_fn=render_librsvg,
                                      description=None if description_error else description)
        from tools.run_plan_b_variations import render
        native_constraints = {name: current_native_constraints(image, svg, renderer)
                              for name, renderer in (('mupdf', render), ('librsvg', render_librsvg))}
        try:
            validate_svg_assertions(svg, description_assertions(description))
            semantics = description_error is None
        except ValueError as exc:
            semantic_failure = description_error or str(exc)
        if case['name'] in manifest['training_names']:
            from tools.evaluate_disk_arrow_recheck import symbol_semantics
            direction = 'left' if case['name'].startswith('GE0039') else 'right'
            semantics = semantics and symbol_semantics(svg, direction) == 1
    reasons = []
    if description_error:
        reasons.append('description_contract')
    if timed_out:
        reasons.append('process_timeout')
    if returncode not in (0,):
        reasons.append('cli_execution_error')
    if not vectors:
        reasons.append('no_exported_vector')
    elif not semantics and 'description_contract' not in reasons:
        reasons.append('description_contract')
    for renderer, metrics in (('mupdf', quality), ('librsvg', independent)):
        if metrics and not metrics['satisfactory']:
            reasons += [renderer+':'+f for f in metrics['failures']]
    reasons += [renderer+':current_native_constraints' for renderer, gates in native_constraints.items()
                if not gates['passed']]
    if renderings > manifest['render_budget']:
        reasons.append('render_budget_exceeded')
    if not contexts:
        reasons.append('missing_search_evidence')
    if any(d.get('stop_reason') == 'time_limit' for d in deadlines):
        reasons.append('worker_time_limit')
    if any(d.get('blocked_svg_reads') for p in (output/'reports').glob('*_reference_access.json')
           for d in [json.loads(p.read_text(encoding='utf-8'))]):
        reasons.append('forbidden_reference_access')
    record = dict(name=case['name'], family=case['family'], split=case['split'], arm=arm,
        passed=not reasons, failures=reasons, returncode=returncode, process_timeout=timed_out,
        total_seconds=total_seconds, search_seconds=search_seconds, renderings=renderings,
        certification_seconds=time.monotonic()-certification_started,
        semantics=semantics, semantic_failure=semantic_failure, quality=quality,
        independent_quality=independent, native_constraints=native_constraints, svg_sha256=svg_hash, contexts=contexts,
        worker_failures=worker_failures, comparisons=comparisons, failed_model_attempts=sum(
            e.get('event') == 'form_model_attempt' and not e.get('pixel_passed', False) for e in events),
        image_sha256=case['image_sha256'], description=description,
        description_sha256=hashlib.sha256(description.encode()).hexdigest(), command=command)
    write(destination/'record.json', record)
    print(json.dumps({k: record[k] for k in ('name', 'arm', 'passed', 'failures', 'total_seconds', 'renderings')}), flush=True)
    return record


def deferred_catalogue_scope(manifest):
    """Retain the frozen manifest while explicitly deferring complex flames."""
    from tools.deferred_flame_tests import partition_flame_cases
    cases = manifest['cases']
    if 'descriptions' in manifest:
        from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
        from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
        mapping = loadDescriptionMappingImpl(str(ROOT/manifest['descriptions']),
                                            get_base_name_from_file_fn=getBaseNameFromFileImpl)
        described = [dict(case,description=case_description(mapping,Path(case['image']).name)[0]) for case in cases]
    else:
        described = cases
    active,deferred = partition_flame_cases(described)
    names = {case['name'] for case in active}
    return dict(manifest,cases=[case for case in cases if case['name'] in names],
                training_names=[name for name in manifest.get('training_names',[]) if name in names]),deferred


def evaluate(args):
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Conversions and benchmarks run on GitHub Actions only')
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    validate_manifest(manifest)
    manifest,deferred = deferred_catalogue_scope(manifest)
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    baseline = args.baseline.resolve()
    actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=baseline, text=True).strip()
    if actual != manifest['baseline_commit']:
        raise ValueError('Baseline checkout is not the pinned revision')
    training = []
    memory = args.output/'training.sqlite3'
    for case in manifest['cases']:
        if case['name'] in manifest['training_names']:
            training.append(run_case(case, 'learned', ROOT, args.output/'training'/case['name'], memory, manifest))
    training_hash = sha(memory) if memory.exists() else None
    if training_hash is None:
        write(args.output/'training-failure.json', dict(training=training))
        raise RuntimeError('No completed form-memory training; comparison would be untrained')
    records = []
    for repeat in range(manifest['repeats']):
        for index, case in enumerate(manifest['cases']):
            if case['shard'] != args.shard:
                continue
            arms = ARMS if (repeat+index) % 2 == 0 else tuple(reversed(ARMS))
            for arm in arms:
                destination = args.output/f'repeat-{repeat}'/case['name']/arm
                path = args.output/f'{case["name"]}-{repeat}-{arm}.sqlite3'
                if arm == 'learned' and memory.exists():
                    shutil.copyfile(memory, path)
                record = run_case(case, arm, baseline if arm == 'baseline' else ROOT,
                                  destination, path, manifest)
                record['repeat'] = repeat
                records.append(record)
    if training_hash != (sha(memory) if memory.exists() else None):
        raise ValueError('Holdout modified training snapshot')
    report = dict(manifest_sha256=sha(args.manifest), shard=args.shard,
        revision=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        baseline_commit=actual, training_sha256=training_hash, training=training, cases=records,
        deferred_cases=deferred,deferred_count=len(deferred))
    write(args.output/'summary.json', report)
    if any(r['process_timeout'] or r['returncode'] != 0 or 'forbidden_reference_access' in r['failures'] or
           'missing_search_evidence' in r['failures'] or 'render_budget_exceeded' in r['failures'] for r in records+training):
        raise SystemExit('Execution/evidence/budget failure; all measurements retained')


def compare(reports, manifest):
    manifest,deferred = deferred_catalogue_scope(manifest)
    records = [r for report in reports for r in report['cases']]
    expected = {(c['name'], repeat, arm) for c in manifest['cases']
                for repeat in range(manifest['repeats']) for arm in ARMS}
    actual = [(r['name'], r['repeat'], r['arm']) for r in records]
    if len(actual) != len(set(actual)) or set(actual) != expected:
        raise ValueError('Incomplete or duplicate paired inventory')
    bindings = {}
    for row in records:
        key = row['name']
        bound = (row['image_sha256'], row['description_sha256'])
        if key in bindings and bindings[key] != bound:
            raise ValueError('Compared input/text bindings differ')
        bindings[key] = bound
    totals = {}
    for split in ('holdout', 'regression'):
        totals[split] = {}
        for arm in ARMS:
            runs = [[r for r in records if r['split'] == split and r['arm'] == arm and r['repeat'] == n]
                    for n in range(manifest['repeats'])]
            totals[split][arm] = dict(count=len(runs[0]), passed=[sum(r['passed'] for r in run) for run in runs],
                **{key: statistics.median(sum(r[key] for r in run) for run in runs)
                   for key in ('total_seconds', 'search_seconds', 'renderings', 'failed_model_attempts')},
                failure_counts=dict(Counter(f for run in runs for r in run for f in r['failures'])))
    lookup = {(r['name'], r['repeat'], r['arm']): r for r in records}
    regressions = [dict(name=name, repeat=repeat, reference=arm)
        for name, repeat, _ in sorted(expected) if _ == 'learned' for arm in ('baseline', 'fixed')
        if lookup[name, repeat, arm]['passed'] and not lookup[name, repeat, 'learned']['passed']]
    before, after = totals['holdout']['baseline'], totals['holdout']['learned']
    accepted = (not regressions and all(a > b for a, b in zip(after['passed'], before['passed']))
                and after['total_seconds'] <= before['total_seconds'])
    return dict(totals=totals, regressions=regressions, ap4_quality_target_met=accepted,
        population_success_estimate=None, estimated_one_third_verified=False,
        scope=manifest['scope'], deferred_cases=deferred,deferred_count=len(deferred),
        manifest_sha256=reports[0]['manifest_sha256'],
        revisions=sorted({r['revision'] for r in reports}),
        baseline_commit=manifest['baseline_commit'], measurements=records,
        training=[dict(shard=r['shard'], sha256=r['training_sha256'], cases=r['training']) for r in reports])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--freeze', action='store_true')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--shard', type=int, choices=range(3), default=0)
    parser.add_argument('--compare', type=Path, nargs='+')
    args = parser.parse_args()
    if args.freeze:
        freeze(args.manifest)
    elif args.compare:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
        reports = [json.loads(p.read_text(encoding='utf-8')) for p in args.compare]
        if len(reports) != manifest['shards'] or len({r['shard'] for r in reports}) != manifest['shards']:
            raise ValueError('Missing or duplicate shards')
        if {r['manifest_sha256'] for r in reports} != {sha(args.manifest)} or len({r['revision'] for r in reports}) != 1:
            raise ValueError('Manifest/revision mismatch')
        result = compare(reports, manifest)
        write(args.output, result)
        print(json.dumps({k: v for k, v in result.items() if k not in {'measurements', 'training'}}, indent=2))
        if result['regressions']:
            raise SystemExit('Paired pass regression; retain failed report')
    else:
        if args.output is None or args.baseline is None:
            parser.error('--output and --baseline are required for Actions evaluation')
        evaluate(args)


if __name__ == '__main__':
    main()
