"""GUI writes inspect the active job, retaining the shared project quota."""
import json
import time
from pathlib import Path
from types import SimpleNamespace
import pytest
from src import imageConverterGui as gui
from src.iCCModules import imageCompositeConverterStorage as storage

FIXTURE=Path(__file__).parent/'fixtures/open_description_medium_template'

@pytest.fixture
def supplied_job(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda: {})
    monkeypatch.setattr(gui,'ROOT',tmp_path)
    monkeypatch.setattr(storage,'ROOT',tmp_path)
    manager=gui.Jobs(tmp_path/'artifacts/gui')
    manager.project_directory=tmp_path/'project'
    uploaded=manager.upload('anonymous.png',(FIXTURE/'source.png').read_bytes())
    manager.attach_sample(uploaded['id'],'provided.svg',(FIXTURE/'template.svg').read_bytes())
    job=manager.jobs[uploaded['id']]
    job['description']=(FIXTURE/'description.txt').read_text(encoding='utf-8')
    yield manager,job
    manager.close()


def test_repeated_start_snapshots_do_not_rescan_all_gui_results(supplied_job,monkeypatch):
    manager,job=supplied_job
    old=manager.directory/'old';old.mkdir();(old/'evidence.json').write_text('{}')
    calls=[];original=storage.tree_bytes
    def inventory(path,**kw):
        calls.append(Path(path))
        return original(path,**kw)
    monkeypatch.setattr(storage,'tree_bytes',inventory)
    monkeypatch.setattr(storage._runtime,'capacity_cache',None,raising=False)
    for index in range(3):
        manager.use_best_svg(job)
    assert manager.directory not in calls, calls
    assert manager.folder(job['id']) in calls
    assert storage.ROOT in calls  # The aggregate project quota is still checked.
    assert (old/'evidence.json').read_text()=='{}'
    manifest=json.loads((manager.folder(job['id'])/'search-starts/manifest.json').read_text())
    assert manifest['candidates']


def test_worker_and_supervisor_share_the_active_job_storage_scope(supplied_job,monkeypatch):
    manager,job=supplied_job
    job.update(status='running',profile='normal',started=time.time(),search_seed=101,
               use_current_svg=True,catalog_background=False)
    captured=[];supervised=[]
    def spawn(command,**kw):
        captured.append(kw['env']['ICC_STORAGE_OUTPUT_ROOT'])
        return SimpleNamespace(returncode=0,args=command)
    monkeypatch.setattr(gui.subprocess,'Popen',spawn)
    monkeypatch.setattr(gui,'wait_with_storage_budget',lambda p,**kw:supervised.append(str(kw['directory'])))
    monkeypatch.setattr(manager,'use_best_svg',lambda *a,**kw:None)
    monkeypatch.setattr(manager,'publish_best',lambda *a:None)
    monkeypatch.setattr(gui,'collect_sample_result',lambda folder,j,code:j.update(status='done',result=False))
    monkeypatch.setattr(gui,'retain_best_preview',lambda *a:None)
    monkeypatch.setattr(gui,'collect_geometric_draft',lambda *a:None)
    manager.run(job['id'])
    assert captured and supervised, job
    assert set(captured+supervised)=={str(manager.folder(job['id']))}
    assert job['status']=='done', job
