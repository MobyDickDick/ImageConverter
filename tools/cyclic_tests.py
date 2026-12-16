"""Persistent least-recently-attempted ordering and read-only web status."""
import json
import time

from tools import manual_test_runner as runner


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        return default


def order_key(node, history):
    previous = history.get(node)
    return (1, previous['finished_at'], node) if previous and previous['status'] != 'not_run' else (0, 0, node)


def remember(history, result, now=None):
    # An unstarted test retains priority. Failed and blocked attempts rotate.
    previous = history.get(result['nodeid'], {})
    history[result['nodeid']] = dict(result, finished_at=time.time() if now is None else now,
                                    attempts=previous.get('attempts', 0)+(result['status'] != 'not_run'))
    problem = (dict(result, finished_at=history[result['nodeid']]['finished_at'])
               if result['status'] in runner.PROBLEMS else previous.get('problem'))
    if result['status'] in {'passed', 'xpassed'}:
        problem = None
    if problem:
        history[result['nodeid']]['problem'] = dict(problem)


def payload(output=None):
    output = runner.OUTPUT if output is None else output
    try:
        history = read_json(output/'cycle-history.json', {})
        state = read_json(output/'background-status.json', {'status': 'not_started'})
        problems = [dict(value, **value['problem']) if value.get('problem') else value
                    for value in history.values() if value.get('problem') or value['status'] in runner.PROBLEMS]
        return dict(state=state, attempted=len(history),
                    failures=sorted((r for r in problems if r['status'] in runner.BAD),
                                    key=lambda r: r['finished_at'], reverse=True),
                    blocked=sorted((r for r in problems if r['status'] in runner.BLOCKED),
                                   key=lambda r: r['finished_at'], reverse=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return dict(state=dict(status='error', detail=str(exc)), attempted=0, failures=[], blocked=[])


def run_cycle(plan):
    current = runner.fingerprint()
    gate = read_json(runner.OUTPUT/'latest-new.json', {})
    if not runner.green_gate(gate, current):
        return 2
    history_path = runner.OUTPUT/'cycle-history.json'
    history = read_json(history_path, {})
    files, new = runner.stage_files('rest', plan)
    folder = runner.OUTPUT/('cycle-'+str(time.time_ns()))
    folder.mkdir(parents=True)
    journal = runner.ResultJournal(folder, history_path)

    def record(result):
        remember(history, result)
        journal.record(result)

    if files:
        runner.run_file('cycle.py', [], [s for values in new.values() for s in values],
                        plan, folder, record, test_files=files, history=history)
    journal.flush()
    return int(bool(journal.errors or journal.history_error))


def main():
    from tools.start_web_server import acquire_lock
    lock = acquire_lock(runner.OUTPUT/'rest.lock')
    if lock is None:
        return 2
    try:
        return run_cycle(runner.load_plan())
    finally:
        lock.close()


if __name__ == '__main__':
    raise SystemExit(main())
