"""Time one real GUI worker; preserve normal HTTP routes and conversion behavior."""
from pathlib import Path
import sys,time,json,threading,functools
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from src import imageConverterGui as gui
local=threading.local()
original=gui.Jobs.run
@functools.wraps(original)
def run(self,job_id):
    local.rows=[]
    start=time.monotonic()
    try:return original(self,job_id)
    finally:
        (Path(__file__).parent/(job_id+'-timings.json')).write_text(json.dumps(dict(job_id=job_id,total=time.monotonic()-start,events=local.rows),indent=2),encoding='utf-8')
gui.Jobs.run=run

def timed(owner,name):
    old=getattr(owner,name)
    @functools.wraps(old)
    def call(*a,**kw):
        start=time.monotonic()
        try:return old(*a,**kw)
        finally:
            rows=getattr(local,'rows',None)
            if rows is not None:rows.append(dict(operation=name,seconds=time.monotonic()-start))
    setattr(owner,name,call)
for name in ('use_best_svg','publish_best'):timed(gui.Jobs,name)
for name in ('saved_svg_quality','result_description_error','ensure_capacity','wait_with_storage_budget','collect_sample_result','retain_best_preview','collect_geometric_draft'):timed(gui,name)
if __name__ == '__main__':
    raise SystemExit(gui.main(['--no-browser']))
