"""Run reviewed CI-failure functions through the existing five-minute worker.
No full-suite baseline is advanced by this narrower diagnostic selection.
"""
import json
from pathlib import Path
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(errors='backslashreplace')
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
from tools import manual_test_runner as runner, test_impact as impact
from tools.start_web_server import acquire_lock
selection = json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))
plan = runner.load_plan()
plan['_affected_nodes'] = selection
plan['_selection_reason'] = 'Reviewed GitHub failure functions and direct regression dependencies; no full approval'
runner.stage_files = lambda stage, plan: (list(selection), {s.split('::', 1)[0]: [s] for s in plan['new']})
impact.baseline_candidate = lambda *a, **kw: None
lock = acquire_lock(runner.OUTPUT/'rest.lock')
if lock is None:
    raise SystemExit('Another test stage is active')
try:
    raise SystemExit(runner.run_stage('rest', plan, show_report=True))
finally:
    lock.close()
