"""The selected GUI time is useful search time, including unsupported wording."""
import io
import json
import os
from pathlib import Path
import shutil
import time
from xml.etree import ElementTree as ET

import pytest
from PIL import Image

from src import imageConverterGui as gui
from src.imageConverterDraft import draft
from src.imageConverterSample import prepare_sample, render_svg

DESCRIPTION = ('Link Kelle mit Griff gegen Rechts. Die Kelle selbst ist ein Kreis. \n\n'
    'Rechts: Zwei gleichseitige Dreicke, welche sich in einem Punkt berühren. '
    'Die Spitze des Griffs der Kelle berührt die zwei Dreiecke ebenfals')


@pytest.fixture
def jobs(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda: {})
    store=gui.Jobs(tmp_path/'jobs')
    store.project_directory=tmp_path/'project'
    yield store
    store.close()


def test_poor_svg_without_description_error_still_starts_continuing_search(jobs,monkeypatch):
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="8" fill="black"/></svg>'
    buffer=io.BytesIO(); Image.fromarray(render_svg(svg,32,24)).save(buffer,format='PNG')
    uploaded=jobs.upload('neutral.png',buffer.getvalue()); job=jobs.jobs[uploaded['id']]
    folder=jobs.folder(job['id']); commands=[]
    job.update(status='running',started=time.time(),profile='thorough',description='Ein Kreis.',search_seed=17)
    class Process:
        returncode=0
        def __init__(self,command,**kwargs):
            commands.append(command)
        def wait(self,timeout):
            assert timeout>0
    def collect(folder,collected,returncode):
        collected.update(result=True,quality='warning',description_error='',status='done')
    monkeypatch.setattr(gui.subprocess,'Popen',Process)
    monkeypatch.setattr(gui,'collect_result',collect)
    monkeypatch.setattr(gui,'retain_best_preview',lambda *a: None)
    monkeypatch.setattr(gui,'collect_geometric_draft',lambda *a: None)
    monkeypatch.setattr(jobs,'publish_best',lambda *a: None)
    jobs.run(job['id'])
    assert len(commands)==2 and 'src.imageConverterDraft' in commands[1]
    remaining=float(commands[1][commands[1].index('--deadline')+1])-time.time()
    assert remaining>230  # No hidden fifteen-second limit.


def test_free_draft_keeps_rendering_new_geometries_and_preserves_best(tmp_path):
    source=tmp_path/'source.png'; output=tmp_path/'geometric-draft.svg'
    Image.new('RGB',(40,30),'white').save(source)
    from PIL import ImageDraw
    image=Image.open(source); draw=ImageDraw.Draw(image)
    draw.ellipse((2,3,17,23),outline='#444444',width=2)
    draw.polygon([(24,2),(37,2),(30,15)],fill='#aaaaaa')
    draw.polygon([(24,28),(37,28),(30,15)],fill='#777777'); image.save(source)
    started=time.time()
    report=draft(source,output,description=DESCRIPTION,deadline=started+2,seed=17)
    assert time.time()-started>=1.8
    assert report['result'] and report['distinct_geometries']>10 and report['evaluations']>10
    assert report['stop_reason']=='time_limit' and not report['model_confirmed']
    prepare_sample(output.read_bytes(),40,30)
    pixels=render_svg(output.read_text(),40,30)
    assert (pixels.max(axis=2)-pixels.min(axis=2)).max()<=1  # No invented colours in a gray source.
    previous=output.read_bytes()
    expired=draft(source,output,description=DESCRIPTION,deadline=time.time()-1,seed=18)
    assert not expired['result'] and output.read_bytes()==previous


@pytest.mark.skipif(os.environ.get('ICC_FULL_GUI_TIME_ACCEPTANCE')!='1',reason='Four-minute Actions acceptance only')
@pytest.mark.per_test_timeout(300,fail_on_timeout=True)
def test_reported_ac0204_uses_four_minutes_and_has_early_visible_output(jobs):
    uploaded=jobs.upload('neutral-user-image.jpg',(gui.ROOT/'artifacts/images_to_convert/AC0204_M.jpg').read_bytes())
    started=jobs.start(uploaded['id'],DESCRIPTION,'thorough',seed=12506858054143445995,use_current_svg=False)
    folder=jobs.folder(started['id']); early=None; observed=[]; began=time.time()
    while jobs.jobs[started['id']]['status']=='running' and time.time()-began<265:
        state=jobs.snapshot(started['id'])
        if state['export_available'] and early is None:
            early=state['elapsed']
        if state.get('search_progress'):
            observed.append(dict(elapsed=state['elapsed'],evaluations=state['search_progress'].get('evaluations',0),
                                 distinct_geometries=state['search_progress'].get('distinct_geometries',0)))
        time.sleep(.5)
    jobs.threads[-1].join(timeout=5)
    result=jobs.snapshot(started['id'])
    evidence=gui.ROOT/'.tmp/gui-search-time-evidence'; evidence.mkdir(parents=True,exist_ok=True)
    (evidence/'job.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (evidence/'progress.json').write_text(json.dumps(dict(first_visible_seconds=early,observations=observed),indent=2))
    for name in ('source.png','result.svg','geometric-draft.svg','geometric-draft.json','console.log','draft-console.log'):
        if (folder/name).is_file():
            shutil.copyfile(folder/name,evidence/name)
    assert result['status']=='done' and result['result'],result
    assert early is not None and early<15,(early,result)
    assert 235<=result['elapsed']<=265,result
    assert result['quality']=='warning' and result['geometric_draft']
    assert result['search_stop_reason']=='time_limit'
    report=json.loads((folder/'geometric-draft.json').read_text())
    assert report['evaluations']>100 and report['distinct_geometries']>100,report
    assert len(observed)>20 and observed[-1]['evaluations']>observed[0]['evaluations']
    svg=(folder/'result.svg').read_text(); prepare_sample(svg.encode(),result['width'],result['height'])
    tags=[node.tag.rsplit('}',1)[-1] for node in ET.fromstring(svg).iter()]
    assert 'image' not in tags and any(tag in tags for tag in ('circle','ellipse','polygon','rect'))
    Image.fromarray(render_svg(svg,result['width']*4,result['height']*4)).save(evidence/'preview.png')
