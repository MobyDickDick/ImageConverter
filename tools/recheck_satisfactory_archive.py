"""Reconvert every archived satisfactory input from a disposable source copy."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys

import numpy as np

from tools.evaluate_diagonal_square_kelle_recheck import measure
from tools.refresh_satisfactory_archive import ARCHIVE, ROOT, digest
from tools.review_conversion_quality import DEFAULT_THRESHOLD
from tools.deferred_flame_tests import partition_flame_cases


def recheck(archive: Path, output: Path, *, extra_cli_args: tuple[str, ...] = (), variant: str | None = None) -> dict:
    if output.exists():
        raise ValueError('Use a fresh recheck output directory')
    index=json.loads((archive/'index.json').read_text(encoding='utf-8'))
    if not index['cases']:
        raise ValueError('The satisfactory archive is empty')
    if variant is not None and sum(c['variant']==variant for c in index['cases'])!=1:
        raise ValueError('Select exactly one existing archive variant')
    active,deferred = partition_flame_cases(index['cases'])
    if variant is not None:
        deferred = [case for case in deferred if case['variant']==variant]
    output.mkdir(parents=True)
    paths=[str(Path(np.__file__).resolve().parents[1]),str(ROOT),*sys.path]
    env=dict(os.environ,TINY_ICC_OUTPUT_VARIATION='0',PYTHONHASHSEED='0',IMAGE_CONVERTER_ISOLATE_SVG_RENDER='0',ICC_FORCE_RECONVERT='1',ICC_SEARCH_SEED='0')
    results=[]
    for mode in ('semantic-only','standard'):
        cases=[c for c in active if c['execution_mode']==mode]
        selected=[c for c in active if c['execution_mode']==mode and (variant is None or c['variant']==variant)]
        if not selected:
            continue
        # Preserve the full standard donor cohort while selecting one actual
        # conversion. The default complete-archive behavior is unchanged.
        inputs=output/(mode+'-inputs')
        inputs.mkdir()
        for case in cases:
            source=archive/case['image']
            if digest(source)!=case['image_sha256'] or digest(archive/case['svg'])!=case['svg_sha256']:
                raise ValueError(f"Archive hash mismatch: {case['variant']}")
            shutil.copyfile(source,inputs/source.name)
        conversion=output/mode
        with (output/(mode+'.log')).open('w',encoding='utf-8') as log:
            completed=subprocess.run([sys.executable,'-I','-c','import sys,runpy; sys.path[:0]='+repr(paths)+
                "; runpy.run_module('tools.recheck_satisfactory_archive',run_name='__main__')",'--_worker',mode,
                str(conversion),str(inputs),'--descriptions-path',str(archive/'descriptions.xml'),
                '--output-dir',str(conversion),'--execution-mode',mode,'--start',variant or 'AC0000','--end',variant or 'ZZ9999','--deterministic-order',*extra_cli_args],
                # The image policy permits 120 seconds per case. A constant
                # batch timeout can kill a healthy complete family mid-run.
                cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,
                timeout=180 if variant is not None else max(900,125*len(cases)+60),check=False)
        if completed.returncode:
            raise RuntimeError(f'Archive conversion failed: {mode}; see {output/(mode+".log")}')
        if mode == 'semantic-only':
            access=json.loads((output/'reference_access.json').read_text(encoding='utf-8'))
            if access['blocked_svg_reads']:
                raise ValueError('Archive reconversion attempted to read reference SVGs')
            # Spawned converters install their own guard; Python audit hooks
            # in this launcher are not inherited by a spawn worker.
            for path in (conversion/'reports').glob('*_reference_access.json'):
                if json.loads(path.read_text(encoding='utf-8'))['blocked_svg_reads']:
                    raise ValueError(f'Archive worker attempted a reference SVG read: {path.name}')
            rows_path = conversion/'reports/conversion_result_map.json'
            if rows_path.exists():
                rows = json.loads(rows_path.read_text(encoding='utf-8'))
                if any(row.get('reference_access', {}).get('blocked_svg_reads') for row in rows.values()):
                    raise ValueError('Archive conversion row reports a blocked reference SVG read')
        for case in selected:
            case_variant=case['variant']
            matches=[p for directory in ('converted_svgs','converted_svg_failed') for p in (conversion/directory).glob('*.svg') if p.stem.casefold()==case_variant.casefold()]
            record=dict(variant=case_variant,execution_mode=mode,passed=False,reason='missing_svg')
            if len(matches)==1:
                measured=measure(archive/case['image'],matches[0])
                mse=measured['metrics']['error_per_pixel']
                passed=math.isfinite(mse) and mse<=DEFAULT_THRESHOLD and '<image' not in measured['svg'].lower()
                record.update(passed=passed,reason='quality_pass' if passed else 'quality_regression',
                              mean_delta2=measured['mean_delta2'],baseline_mean_delta2=case['mean_delta2'],metrics=measured['metrics'])
            results.append(record)
    report=dict(schema_version='satisfactory_archive_recheck_v1',case_count=len(results),
                passed=sum(c['passed'] for c in results),cases=results,threshold=DEFAULT_THRESHOLD,
                deferred_cases=deferred,deferred_count=len(deferred))
    report['higher_mean_delta2']=[c['variant'] for c in results if 'mean_delta2' in c
        and c['mean_delta2']>c['baseline_mean_delta2']+max(1e-6,c['baseline_mean_delta2']*1e-6)]
    if (output/'reference_access.json').exists():
        report['reference_access']=json.loads((output/'reference_access.json').read_text(encoding='utf-8'))
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return report


def recheck_partitioned(archive: Path, output: Path, max_cases: int, *, extra_cli_args: tuple[str, ...] = (),
                        workers: int = 1) -> dict:
    """Bound lifetimes; retain semantic families and the compatibility cohort."""
    if max_cases < 1:
        raise ValueError('max_cases must be positive')
    if workers < 1:
        raise ValueError('workers must be positive')
    if output.exists():
        raise ValueError('Use a fresh recheck output directory')
    index = json.loads((archive/'index.json').read_text(encoding='utf-8'))
    active,deferred = partition_flame_cases(index['cases'])
    families = {}
    for case in active:
        mode = case['execution_mode']
        # Compatibility transfer can use donors from another family in the
        # same batch. Its entire cohort must retain that shared context.
        key = (mode, '' if mode == 'standard' else case['variant'].split('_', 1)[0])
        families.setdefault(key, []).append(case)
    partitions, pending = [], []
    for key in sorted(families):
        cases = families[key]
        if len(cases) > max_cases:
            if key[0] == 'standard':
                if pending:
                    partitions.append(pending)
                    pending = []
                partitions.append(cases)
                continue  # Compatibility donors must retain their full cohort.
            raise ValueError('A family exceeds --max-cases-per-worker; increase the limit')
        if len(pending)+len(cases) > max_cases:
            partitions.append(pending)
            pending = []
        pending.extend(cases)
    if pending:
        partitions.append(pending)
    if not partitions and not deferred:
        raise ValueError('The satisfactory archive is empty')
    output.mkdir(parents=True)
    results, drifts, worker_reports = [], [], []

    def run_partition(item):
        number, cases = item
        snapshot = output/f'archive_{number:02}'
        snapshot.mkdir()
        subset = {**index, 'case_count': len(cases), 'cases': [
            {**case, 'image': str((archive/case['image']).resolve()),
             'svg': str((archive/case['svg']).resolve())} for case in cases]}
        (snapshot/'index.json').write_text(json.dumps(subset, indent=2)+'\n', encoding='utf-8')
        shutil.copyfile(archive/'descriptions.xml', snapshot/'descriptions.xml')
        worker = (recheck(snapshot, output/f'worker_{number:02}', extra_cli_args=extra_cli_args)
                  if extra_cli_args else recheck(snapshot, output/f'worker_{number:02}'))
        print(f"Archive worker {number}/{len(partitions)}: {worker['passed']}/{worker['case_count']}", flush=True)
        return number, worker

    # Each batch owns its subprocess, logs and source copy. Families and the
    # full compatibility cohort stay together even when batches run in parallel.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for number, worker in pool.map(run_partition, enumerate(partitions, 1)):
            results.extend(worker['cases'])
            drifts.extend(worker['higher_mean_delta2'])
            worker_reports.append({'worker': number, 'case_count': worker['case_count'],
                                   'passed': worker['passed']})
    expected = sorted(case['variant'] for case in active)
    if sorted(case['variant'] for case in results) != expected:
        raise ValueError('Partitioned recheck lost or duplicated archive cases')
    report = dict(schema_version='satisfactory_archive_recheck_v1', case_count=len(results),
                  passed=sum(case['passed'] for case in results), cases=results,
                  threshold=DEFAULT_THRESHOLD, higher_mean_delta2=drifts,
                  workers=worker_reports, concurrent_workers=workers, max_cases_per_worker=max_cases,
                  deferred_cases=deferred,deferred_count=len(deferred),
                  reference_access={'blocked_svg_reads': []})
    (output/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    return report


def main() -> int:
    if len(sys.argv)>1 and sys.argv[1]=='--_worker':
        random.seed(0)
        np.random.seed(0)
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
        if sys.argv[2]=='semantic-only':
            from tools.run_plan_b_variations import converter_worker
            return converter_worker(sys.argv[3:])
        from src.imageCompositeConverter import main as convert
        return convert(sys.argv[4:])
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive',type=Path,default=ROOT/ARCHIVE)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--max-cases-per-worker',type=int,default=0,
                        help='Bound each process while retaining complete families; 0 uses one batch')
    parser.add_argument('--no-isolate-conversion', action='store_true',
                        help='Run the direct CLI control for a paired supervision comparison')
    args=parser.parse_args()
    if args.max_cases_per_worker < 0:
        parser.error('--max-cases-per-worker must be nonnegative')
    extra = {'extra_cli_args': ('--no-isolate-conversion',)} if args.no_isolate_conversion else {}
    report=(recheck_partitioned(args.archive.resolve(),args.output_dir.resolve(),args.max_cases_per_worker, **extra)
            if args.max_cases_per_worker else recheck(args.archive.resolve(),args.output_dir.resolve(), **extra))
    print(f"Satisfactory archive recheck: {report['passed']}/{report['case_count']}; deferred: {report['deferred_count']}")
    return 0 if report['passed']==report['case_count'] else 2


if __name__=='__main__':
    raise SystemExit(main())
