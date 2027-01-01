"""One complete GUI conversion; no suite, retry campaign, or catalogue writes."""
from pathlib import Path
import json,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
OUT=Path(__file__).parent
label=sys.argv[1]
manifest=OUT/(label+'-job.json')
if manifest.exists():raise SystemExit('Existing job manifest: inspect it instead of starting a duplicate')
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
record=dict(api_timings=[],profile='normal',seed=101)
def req(path,data=None,mime='application/json',timeout=60):
    start=time.monotonic()
    with op.open(urllib.request.Request('http://127.0.0.1:8766'+path,data=data,
        headers={'Content-Type':mime,'X-ImageConverter':'1'}),timeout=timeout) as response:
        result=json.load(response)
    record['api_timings'].append(dict(endpoint=path,seconds=time.monotonic()-start))
    return result
for turn in range(30):
    try:config=req('/api/config',timeout=3);break
    except OSError:
        if turn==29:raise
        time.sleep(1)
from src.imageConverterGui import source_revision
assert config['source_revision']==source_revision(), 'Server still uses old source'
record['source_revision']=config['source_revision']
f=ROOT/'tests/fixtures/open_description_medium_template'
j=req('/api/upload?name=Vorlagenpruefung_M.png',(f/'source.png').read_bytes(),'image/png')
record['job_id']=j['id'];manifest.write_text(json.dumps(record,indent=2),encoding='utf-8')
req('/api/jobs/'+j['id']+'/sample?name=provided.svg',(f/'template.svg').read_bytes(),'image/svg+xml')
manifest.write_text(json.dumps(record,indent=2),encoding='utf-8')
j=req('/api/jobs/'+j['id']+'/start',json.dumps(dict(description=(f/'description.txt').read_text(encoding='utf-8'),
    profile='normal',seed=101,use_current_svg=False)).encode())
manifest.write_text(json.dumps(record,indent=2),encoding='utf-8')
print('started',record['job_id'],flush=True)
