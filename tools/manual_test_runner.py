"""Two manually started stages; one worker per module, bounded per test.

No conversion benchmarks, archive refresh or CI dispatch. A stuck worker is
killed with its own descendants and restarted only for its remaining tests.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'tools/manual_test_plan.json'
OUTPUT = ROOT/'.tmp/manual-tests'
SECONDS = 300
BAD = {'failed', 'error'}
BLOCKED = {'timeout', 'not_run', 'blocked'}
PROBLEMS = BAD | BLOCKED


def matches_selector(node, selector):
    return node == selector or node.startswith(selector+'::') or node.startswith(selector+'[')


def excluded_node(node, policy):
    name = Path(node.split('::', 1)[0]).name
    return (any(fnmatch.fnmatchcase(name, p) for p in policy['exclude_files']) or
            any(fnmatch.fnmatchcase(node, p) for p in policy['exclude_nodes']))


def load_plan(path=PLAN):
    plan = json.loads(path.read_text(encoding='utf-8'))
    if (not isinstance(plan,dict) or any(not isinstance(plan.get(key),list)
            or any(not isinstance(value,str) for value in plan[key])
            for key in ('new','exclude_files','exclude_nodes'))):
        raise ValueError('new, exclude_files und exclude_nodes müssen Listen von Zeichenketten sein.')
    for selector in plan['new']:
        file = selector.split('::', 1)[0]
        resolved = (ROOT/file).resolve()
        if not file.startswith('tests/') or not resolved.is_relative_to(ROOT/'tests') or not resolved.is_file():
            raise ValueError(f'Ungültiger neuer Test: {selector}')
        if excluded_node(selector, plan):
            raise ValueError(f'Neuer Test widerspricht den Ausschlüssen: {selector}')
    contracts=plan.get('rest_contracts',[])
    if not isinstance(contracts,list) or any(not isinstance(rule,dict) or not isinstance(rule.get('path'),str)
            or not isinstance(rule.get('signatures'),dict) or not isinstance(rule.get('reason'),str)
            or not isinstance(rule.get('include'),list) or any(not isinstance(s,str) for s in rule['include'])
            for rule in contracts):
        raise ValueError('rest_contracts benötigt genaue Änderungsnachweise, Gründe und Testfunktionslisten.')
    return plan


def stage_files(stage, plan, root=ROOT):
    new = {}
    for selector in plan['new']:
        new.setdefault(selector.split('::', 1)[0], []).append(selector)
    if stage == 'new':
        return list(new), new
    files = [p.relative_to(root).as_posix() for p in sorted((root/'tests').rglob('test_*.py'))]
    if root == ROOT:
        from tools.test_function_impact import select_test_functions
        if plan.get('_full'):
            reason = 'Vollauswahl ausdrücklich mit --full gewählt'
        else:
            selected, reason = select_test_functions(root, files, base_ref=plan.get('_base_ref'),
                                                    contracts=plan.get('rest_contracts'))
            selected = {path:[node for node in nodes if not excluded_node(node,plan)
                              and not any(matches_selector(node,s) for s in new.get(path,[]))]
                        for path,nodes in selected.items()}
            selected = {path:nodes for path,nodes in selected.items() if nodes}
            reason += '; rest nach new/Ausschlüssen: '+str(sum(map(len,selected.values())))+' Funktionen'
            plan['_affected_nodes'] = selected
            files = list(selected)
        plan['_selection_reason'] = reason
        print('Testauswahl: '+reason, flush=True)
    return [p for p in files if not excluded_node(p, plan) and p not in new.get(p, [])], new


def fingerprint(root=ROOT):
    from tools.test_impact import source_files, environment_signature
    digest = hashlib.sha256()
    for path in source_files(root):
        if path.is_file():
            digest.update(path.relative_to(root).as_posix().encode('utf-8')+b'\0')
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024*1024), b''):
                    digest.update(block)
    digest.update(json.dumps(environment_signature(), sort_keys=True).encode('utf-8'))
    return digest.hexdigest()


def green_gate(report, current):
    return (report.get('stage') == 'new' and report.get('status') == 'passed'
            and report.get('fingerprint') == current and report.get('fingerprint_after') == current)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                         prefix=path.name+'.', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(value, ensure_ascii=False, indent=2)+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        for attempt in range(8):
            try:
                temporary.replace(path)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(.05 * (attempt+1))
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass  # Cleanup must not hide the actual write/replace error.


class ResultJournal:
    """Keep the run journal before updating the shared web history.

    A locked history must never terminate a worker or lose its remaining events.
    Pending updates are retried on the next result and at stage completion.
    """
    def __init__(self, folder, history_path):
        self.path = folder/'results.jsonl'
        self.history_path = history_path
        self.pending = []
        self.errors = []
        self.history_error = None

    def record(self, result):
        try:
            with self.path.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(result, ensure_ascii=False)+'\n')
                stream.flush()
                os.fsync(stream.fileno())
        except OSError as exc:
            self.errors.append('Ergebnisjournal: '+str(exc))
            print(self.errors[-1], file=sys.stderr, flush=True)
        self.pending.append(dict(result))
        self.flush()

    def flush(self):
        if not self.pending:
            return
        from tools.cyclic_tests import read_json, remember
        try:
            history = read_json(self.history_path, {})
            for result in self.pending:
                remember(history, result)
            write_json(self.history_path, history)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            self.history_error = 'Web-Testhistorie: '+str(exc)
            print(self.history_error+'; Ergebnisse bleiben im Laufprotokoll.', file=sys.stderr, flush=True)
        else:
            self.pending.clear()
            self.history_error = None


def stage_status(results):
    counts = Counter(r['status'] for r in results)
    if any(counts[s] for s in BAD):
        return 'failed'
    if any(counts[s] for s in BLOCKED) or counts['passed']+counts['xpassed'] == 0:
        return 'incomplete'
    return 'passed'


class EventTail:
    def __init__(self, path):
        self.path, self.position, self.pending = path, 0, b''

    def read(self):
        if not self.path.exists():
            return []
        with self.path.open('rb') as stream:
            stream.seek(self.position)
            self.pending += stream.read()
            self.position = stream.tell()
        lines = self.pending.split(b'\n')
        self.pending = lines.pop()
        return [json.loads(line.decode('utf-8')) for line in lines if line]


def stop_worker(process):
    if process.poll() is not None:
        return
    if os.name == 'nt':
        try:
            subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, check=False)
        except (OSError, subprocess.TimeoutExpired):
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()


def worker_environment(selection, events, workspace=None):
    env = dict(os.environ)
    # The parent owns the generous deadline, including Windows/native hangs.
    env.update(IMAGE_CONVERTER_MANUAL_TESTS='1', PYTEST_PER_TEST_TIMEOUT_SECONDS='0',
               MANUAL_TEST_SELECTION=str(selection), MANUAL_TEST_EVENTS=str(events),
               PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTEST_ADDOPTS='',
               PYTEST_DISABLE_PLUGIN_AUTOLOAD='1', PYTHONDONTWRITEBYTECODE='1',
               ICC_EVIDENCE_REGISTRY=str(Path(selection).parent/'evidence-metadata.json'))
    if workspace is not None:
        env['ICC_TEST_WORKSPACE'] = str(workspace)
    for name in ('RUN_HEAVY_CONVERSION_TESTS', 'RECHECK_SATISFACTORY_ARCHIVE'):
        env.pop(name, None)
    return env


def run_file(file, include, exclude, plan, folder, record, completed=(), *, test_files=None, history=None):
    done, collected = set(completed), None
    attempt = 0
    while True:
        attempt += 1
        attempt_dir = folder/file.removesuffix('.py')/str(attempt)
        attempt_dir.mkdir(parents=True, exist_ok=True)
        selection, events = attempt_dir/'selection.json', attempt_dir/'events.jsonl'
        log = attempt_dir/'pytest.log'
        selected = dict(include=include, exclude=exclude, done=sorted(done), policy=plan)
        if history is not None:
            selected['history'] = history
        write_json(selection, selected)
        from tools.test_workspace import worker_workspace
        workspace_state = {}
        with worker_workspace(attempt_dir, workspace_state) as artifacts:
            command = [sys.executable, '-u', '-m', 'pytest', '-p', 'tools.manual_pytest_events',
                       '-o', 'addopts=', '--maxfail=0', '-vv', '--tb=short', '-ra', '--color=no',
                       f'--basetemp={artifacts}',
                       f'--junitxml={attempt_dir / "junit.xml"}', *(test_files or [file])]
            before = len(done)
            active, since = None, time.monotonic()
            reader = EventTail(events)
            stopped = False
            storage_checked = time.monotonic()
            attempt_failed = False

            def consume():
                nonlocal active, since, collected, attempt_failed
                for event in reader.read():
                    kind = event['event']
                    if kind == 'collected':
                        collected = event['nodes']
                    elif kind == 'start':
                        active, since = event['nodeid'], time.monotonic()
                        print('  START '+active, flush=True)
                    elif kind == 'finish':
                        node = event['nodeid']
                        if node not in done:
                            record(dict(event, log=str(log),artifacts=str(artifacts), artifacts_retained=False))
                            done.add(node)
                            attempt_failed |= event['status'] in BAD
                        active, since = None, time.monotonic()
                    elif kind == 'collection_error':
                        attempt_failed = True
                        record(dict(nodeid=event['nodeid'] or file, status='error',
                                    detail=event['detail'], log=str(log)))

            with log.open('wb') as stream:
                options = ({'creationflags':subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt'
                           else {'start_new_session':True})
                process = subprocess.Popen(command, cwd=ROOT, env=worker_environment(selection, events, artifacts),
                                           stdout=stream, stderr=subprocess.STDOUT, **options)
                try:
                    while True:
                        consume()
                        if process.poll() is not None:
                            consume()
                            break
                        if time.monotonic()-since >= SECONDS:
                            node = active or file+'::[collection-or-session]'
                            record(dict(nodeid=node, status='timeout', seconds=SECONDS, log=str(log),
                                        detail='Fünf Minuten ohne Testabschluss; eigener Worker samt Unterprozessen beendet.'))
                            if active:
                                done.add(active)
                            stop_worker(process)
                            consume()
                            stopped = True
                            break
                        if time.monotonic() - storage_checked >= 1.:
                            from src.iCCModules.imageCompositeConverterStorage import tree_bytes
                            from tools.test_workspace import WORKSPACE_BYTES
                            storage_checked = time.monotonic()
                            if tree_bytes(artifacts) > WORKSPACE_BYTES:
                                node = active or file+'::[collection-or-session]'
                                record(dict(nodeid=node, status='blocked', log=str(log),
                                            detail='Temporäre Testdaten überschreiten 64 MB; eigener Worker beendet und Arbeitsbereich freigegeben.'))
                                if active:
                                    done.add(active)
                                stop_worker(process)
                                consume()
                                stopped = True
                                break
                        time.sleep(.1)
                except BaseException:
                    workspace_state['failed'] = True
                    stop_worker(process)
                    raise
                finally:
                    workspace_state['failed'] = workspace_state.get('failed', False) or attempt_failed or stopped or process.returncode not in (0, 5)
        from tools.evaluation_metadata import release as release_evaluation_metadata
        release_evaluation_metadata(attempt_dir / 'evidence-metadata.json')
        remaining = set(collected or [])-done
        if collected is None:
            if not attempt_failed and not stopped:
                record(dict(nodeid=file, status='error', detail='Worker lieferte keine abgeschlossene Testsammlung.', log=str(log)))
            return
        if not remaining:
            if collected == [] and not done and include:
                record(dict(nodeid=file, status='error', detail='Kein neuer Test ausgewählt.', log=str(log)))
            if (process.returncode not in (0, 5) and not attempt_failed and not stopped):
                record(dict(nodeid=file, status='error', detail=f'Worker-Abbruch: Exitcode {process.returncode}', log=str(log)))
            return
        if not stopped and active and active not in done:
            record(dict(nodeid=active, status='error', detail=f'Worker-Abbruch: Exitcode {process.returncode}', log=str(log)))
            done.add(active)
        if len(done) == before:
            for node in sorted(set(collected)-done):
                record(dict(nodeid=node, status='not_run', detail='Worker ohne Testfortschritt abgebrochen.', log=str(log)))
            return
        print('  Worker neu starten; bereits abgeschlossene Tests werden ausgelassen.', flush=True)


def discard_successful_test_data(attempt_dir):
    """The worker has exited; keep its logs/results, release generated fixtures."""
    attempt_dir = Path(attempt_dir).resolve()
    artifacts = attempt_dir / 'artifacts'
    if artifacts.is_dir() and not artifacts.is_symlink() and artifacts.resolve().is_relative_to(attempt_dir):
        shutil.rmtree(artifacts)
        write_json(attempt_dir / 'test-data-retention.json', {
            'artifacts_retained': False,
            'reason': 'Successful worker exited; generated test data removed. Logs and results retained.'})


def format_test_report(report):
    """The report of this invocation, including skips and failure log paths."""
    counts = report.get('counts',{})
    lines = [f'=== Testbericht: {report["stage"]} / {report["status"]} ===']
    results = report.get('results', [])
    for result in sorted(results, key=lambda r: (r['status'] in BLOCKED, r['status'] not in PROBLEMS)):
        if result['status']=='passed':
            continue
        label = 'BLOCKIERT / '+result['status'].upper() if result['status'] in BLOCKED else result['status'].upper()
        lines.append(f'[{label}] {result["nodeid"]}')
        detail = result.get('detail','').strip()
        if detail:
            lines.append(detail)
        if result.get('log'):
            lines.append('Log: '+result['log'])
        if result.get('artifacts'):
            lines.append('Testdaten: '+result['artifacts'])
    lines.extend([f'Ergebnis: {report["stage"]} / {report["status"]}',
                  ', '.join(f'{key}: {value}' for key,value in sorted(counts.items())) or 'Keine Testergebnisse.',
                  'Berichtsordner: '+report['folder']])
    lines.extend('Protokollfehler: '+error for error in report.get('logging_errors', []))
    return '\n'.join(lines)+'\n'


def failed_selection(previous, allowed_files, plan):
    selected = {}
    for row in previous.get('results', []):
        node = row.get('nodeid', '')
        file = node.split('::', 1)[0]
        if row.get('status') in PROBLEMS and file in allowed_files and not excluded_node(node, plan):
            selected.setdefault(file, []).append(node)
    return selected


def run_stage(stage, plan, *, show_report=False, resume=False, failed_only=False):
    from tools.test_impact import BASELINE_NAME, baseline_candidate, capture_state, load_baseline
    stamp = datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8]
    folder = OUTPUT/stamp/stage
    folder.mkdir(parents=True)
    current = fingerprint()
    baseline = load_baseline(OUTPUT/BASELINE_NAME) if stage == 'rest' else None
    state_before = capture_state(ROOT) if stage == 'rest' else None
    if stage == 'rest':
        latest = OUTPUT/'latest-new.json'
        if not latest.is_file() or not green_gate(json.loads(latest.read_text(encoding='utf-8')), current):
            print('Stufe rest gesperrt: zuerst run_tests.bat new mit unverändertem Code grün abschliessen.')
            return 2
    try:
        files, new = stage_files(stage, plan)
    except ValueError as exc:
        report = dict(stage=stage, status='selection_blocked', scope='affected_since_last_success',
                      folder=str(folder), results=[], counts={}, detail=str(exc), fingerprint=current)
        write_json(folder/'summary.json', report)
        write_json(OUTPUT/f'latest-{stage}.json', report)
        print('Testauswahl gesperrt: '+str(exc)+' Kein Gesamtlauf gestartet.', flush=True)
        return 2
    retry = {}
    previous_retry = None
    if failed_only:
        source = OUTPUT/'latest-rest.json'
        previous_retry = json.loads(source.read_text(encoding='utf-8')) if source.exists() else {}
        retry = failed_selection(previous_retry, files, plan)
        files = [file for file in files if file in retry]
    report = dict(stage=stage, status='running', fingerprint=current, folder=str(folder),
                  timeout_seconds=SECONDS, excluded_policy=plan, results=[], files=files,
                  scope='previous_failures' if failed_only else 'affected_since_last_success',
                  comparison_baseline=baseline.get('report') if baseline else None,
                  selection_reason=plan.get('_selection_reason'),
                  full_requested=bool(plan.get('_full')),
                  selected_test_functions=plan.get('_affected_nodes'))
    if failed_only:
        report['retry_of'] = previous_retry.get('folder')
        report['requested_nodes'] = retry
    latest = OUTPUT/f'latest-{stage}.json'
    if resume and stage == 'rest' and latest.is_file():
        previous = json.loads(latest.read_text(encoding='utf-8'))
        if previous.get('fingerprint') == current and previous.get('status') in {'running', 'interrupted'}:
            journal = Path(previous['folder'])/'results.jsonl'
            if journal.is_file():
                for line in journal.read_text(encoding='utf-8').splitlines():
                    try:
                        report['results'].append(json.loads(line))
                    except ValueError:
                        continue  # A hard stop may leave the final journal line incomplete.
            report['resumed_from'] = previous['folder']
    write_json(latest, report)
    for result in report['results']:
        with (folder/'results.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(result, ensure_ascii=False)+'\n')
    failures = folder/'failures.txt'
    blocked = folder/'blocked.txt'
    journal = ResultJournal(folder, OUTPUT/'cycle-history.json')

    def record(result):
        report['results'].append(result)
        journal.record(result)
        status, node = result['status'], result['nodeid']
        print(f'  {status.upper():8} {node}', flush=True)
        if status in PROBLEMS:
            target = blocked if status in BLOCKED else failures
            try:
                with target.open('a', encoding='utf-8') as stream:
                    stream.write(f'[{status.upper()}] {node}\n{result.get("detail", "")}\nLog: {result.get("log", "")}\n\n')
            except OSError as exc:
                journal.errors.append('Detailprotokoll: '+str(exc))
            print('    Details: '+str(target), flush=True)

    if stage=='new' and not files:
        print('Keine neuen Testfälle im Plan; keine Tests gestartet. Bestehende Tests gehören zu rest.', flush=True)
    print(f'Stufe {stage}: {len(files)} Module; je Test {SECONDS}s. Protokolle: {folder}', flush=True)
    try:
        for i, file in enumerate(files, 1):
            print(f'[{i}/{len(files)}] {file}', flush=True)
            try:
                run_file(file, new[file] if stage == 'new' else (retry.get(file, []) if failed_only
                                  else plan.get('_affected_nodes', {}).get(file, [])),
                         new.get(file, []) if stage == 'rest' else [], plan, folder, record,
                         completed=[r['nodeid'] for r in report['results']
                                    if r['nodeid'].startswith(file+'::') and r['status'] != 'not_run'])
            except (OSError, ValueError) as exc:
                record(dict(nodeid=file, status='error', detail=str(exc)))
        empty_new = (stage=='new' and plan.get('new')==[] and not files and not report['results'])
        empty_rest = (stage == 'rest' and not failed_only and not files and not report['results']
                      and (baseline is not None or bool(plan.get('_selection_reason'))))
        report['status'] = 'passed' if empty_new or empty_rest else stage_status(report['results'])
        if failed_only and (report['status'] == 'passed' or not files):
            report['status'] = 'selected_passed'
    except KeyboardInterrupt:
        report['status'] = 'interrupted'
        print('Manueller Abbruch; weitere Tests werden nicht gestartet.')
    finally:
        report['fingerprint_after'] = fingerprint()
        state_after = capture_state(ROOT) if stage == 'rest' else None
        if report['fingerprint_after'] != current or state_before != state_after:
            report['status'] = 'failed'
            record(dict(nodeid='source_state', status='error', detail='Quellcode/Testplan während des Laufs verändert.'))
        journal.flush()
        report['logging_errors'] = journal.errors + ([journal.history_error] if journal.history_error else [])
        if report['logging_errors']:
            report['status'] = 'failed'
        report['counts'] = dict(Counter(r['status'] for r in report['results']))
        write_json(folder/'summary.json', report)
        write_json(latest, report)
        if stage == 'rest' and report['status'] == 'passed' and not failed_only:
            candidate = baseline_candidate(report, state_before, state_after)
            if candidate is not None:
                try:
                    write_json(OUTPUT/BASELINE_NAME, candidate)
                except OSError as exc:
                    report['logging_errors'].append('Erfolgreiche Vergleichsbasis nicht gespeichert: '+str(exc))
                    report['status'] = 'failed'
                    write_json(folder/'summary.json', report)
                    write_json(latest, report)
        from src.imageConverterTemporary import clean_temporary
        clean_temporary(ROOT, tests_locked=True, force=True)
        summary = (f'Stufe {stage}: {report["status"]}\n{report["counts"]}\nFehler: {failures}\n'
                   f'Blockiert: {blocked}\n'+'\n'.join(report['logging_errors'])+'\n')
        (folder/'summary.txt').write_text(summary, encoding='utf-8')
        print(summary, flush=True)
        if show_report:
            print(format_test_report(report),flush=True)
    return 0 if report['status'] in {'passed', 'selected_passed'} else 3 if report['status'] == 'incomplete' else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('new', 'rest', 'all', 'plan'), nargs='?', default='new')
    parser.add_argument('--report',action='store_true',help='Ausführlichen Abschlussbericht einschliesslich Skips anzeigen.')
    parser.add_argument('--failed-only', action='store_true', help='Nur vorherige Rest-Fehler nachprüfen; ausdrücklich keine vollständige Restabnahme.')
    parser.add_argument('--full', action='store_true', help='Vollständige Restprüfung ausdrücklich anfordern; niemals automatischer Rückfall.')
    parser.add_argument('--base-ref', help='Für die Änderungsprüfung ausdrücklich mit diesem Git-Commit vergleichen.')
    parser.add_argument('--resume', action='store_true', help='Unterbrochenen rest-Lauf bei gleichem Code fortsetzen.')
    args = parser.parse_args(argv)
    if args.failed_only and args.stage != 'rest':
        parser.error('--failed-only ist nur für rest zulässig')
    try:
        plan = load_plan()
    except (ValueError, OSError) as exc:
        print('Ungültiger Testplan: '+str(exc))
        return 2
    if args.full:
        plan['_full'] = True
    if args.base_ref:
        plan['_base_ref'] = args.base_ref
    if args.stage == 'plan':
        try:
            selected = {s:stage_files(s, plan)[0] for s in ('new','rest')}
        except ValueError as exc:
            print('Testauswahl gesperrt: '+str(exc)+' Kein Gesamtlauf gestartet.')
            if hasattr(exc, 'selected_test_functions'):
                review_path = OUTPUT/'selection-review.json'
                write_json(review_path, dict(status='selection_blocked',
                                             changed_definitions=getattr(exc, 'changed_definitions', {}),
                                             selected_test_functions=exc.selected_test_functions))
                print('Zuordnung zur Prüfung: '+str(review_path))
            return 2
        print(json.dumps(selected, ensure_ascii=False, indent=2))
        if '_affected_nodes' in plan:
            print('Testfunktionen: '+json.dumps(plan['_affected_nodes'], ensure_ascii=False, indent=2))
        print('Ausschlüsse: '+json.dumps({k:v for k,v in plan.items() if k != 'new'}))
        return 0
    if args.stage == 'all':
        options = [*(['--report'] if args.report else []), *(['--full'] if args.full else []), *(['--base-ref', args.base_ref] if args.base_ref else [])]
        result = main(['new', *options])
        return result or main(['rest', *options])
    if args.stage in {'new', 'rest'}:
        from tools.start_web_server import acquire_lock
        lock = acquire_lock(OUTPUT/'rest.lock')
        if lock is None:
            print('Ein Testlauf ist bereits aktiv; kein paralleler Lauf gestartet.')
            for stage in ('new','rest'):
                try:
                    current = json.loads((OUTPUT/f'latest-{stage}.json').read_text(encoding='utf-8'))
                except (OSError,ValueError):
                    continue
                if current.get('status')=='running':
                    print(f"Gemeldete aktive Stufe: {stage}; Protokolle: {current.get('folder',OUTPUT)}")
            print('Die Sperre wird vom laufenden Prozess gehalten; die Sperrdatei nicht löschen.')
            return 2
        try:
            return run_stage(args.stage, plan, show_report=args.report, failed_only=args.failed_only, **({'resume': True} if args.resume else {}))
        finally:
            lock.close()
    return run_stage(args.stage, plan,show_report=args.report)


if __name__ == '__main__':
    raise SystemExit(main())
