"""All display/export paths must protect a usable template, even without metrics."""
from pathlib import Path
import shutil
import threading
from http.client import HTTPConnection

import pytest
from src import imageConverterGui as gui
from src.imageConverterPreview import AttemptJournal

FIXTURE=Path(__file__).parent/'fixtures/template_size_adaptation'


@pytest.fixture
def delivery_job(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    manager=gui.Jobs(tmp_path/'jobs')
    key='a'*32
    job=dict(id=key,name='anonymous.jpg',width=25,height=20,status='done',result=True,
             quality='warning',sample=True,sample_explicit=True,use_current_svg=True,
             description='',conversion_policy='description_guided_v1')
    manager.jobs[key]=job
    folder=manager.folder(key);folder.mkdir()
    for source,dest in [('source.png','source.png'),('template.svg','sample.svg'),
                        ('rejected-manual.svg','manual-preview.svg'),('rejected-manual.svg','result.svg')]:
        shutil.copyfile(FIXTURE/source,folder/dest)
    yield manager,job,folder
    manager.close()


@pytest.mark.parametrize('status',['running','done'])
def test_failed_reference_measurement_cannot_enable_unchecked_manual_export(delivery_job,monkeypatch,status):
    manager,job,folder=delivery_job
    job['status']=status
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *a:None)
    monkeypatch.setattr(gui,'result_inventory_error',lambda *a,**k:'')
    assert manager.export_file(job['id'])==folder/'sample.svg'


def test_recovery_cannot_bypass_template_when_its_inventory_is_unresolved(delivery_job,monkeypatch):
    manager,job,folder=delivery_job
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *a:None)
    monkeypatch.setattr(gui,'result_inventory_error',lambda *a,**k:'unexpected_described_objects')
    journal=AttemptJournal(folder)
    journal.append((folder/'manual-preview.svg').read_text(encoding='utf-8'),.01)
    def forbidden(*a,**k):
        raise AssertionError('A usable active template must not fall through to unchecked journal recovery')
    monkeypatch.setattr(AttemptJournal,'best',forbidden)
    assert manager.export_file(job['id'])==folder/'sample.svg'


def test_export_uses_independent_preview_comparison_too(delivery_job,monkeypatch):
    manager,job,folder=delivery_job
    shutil.copyfile(FIXTURE/'improved.svg',folder/'result.svg')
    monkeypatch.setattr(gui,'result_inventory_error',lambda *a,**k:'')
    monkeypatch.setattr(gui,'result_known_geometry_error',lambda *a,**k:'')
    monkeypatch.setattr(gui,'template_structure_error',lambda *a,**k:'')
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *a:dict(passed=False))
    calls=[]
    def compare(job,candidate,reference):
        calls.append(candidate)
        return False
    monkeypatch.setattr(manager,'preview_improves_reference',compare)
    assert manager.export_file(job['id'])==folder/'sample.svg'
    assert folder/'result.svg' in calls


@pytest.mark.parametrize('asset',['result','export'])
def test_http_result_and_export_share_the_safe_delivery_selection(delivery_job,monkeypatch,asset):
    manager,job,folder=delivery_job
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *a:None)
    monkeypatch.setattr(gui,'result_inventory_error',lambda *a,**k:'')
    monkeypatch.setattr(manager,'snapshot',lambda key:dict(job))
    server=gui.GuiServer(('127.0.0.1',0),manager)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    connection=HTTPConnection(*server.server_address,timeout=5)
    try:
        connection.request('GET',f'/api/jobs/{job["id"]}/{asset}')
        response=connection.getresponse()
        assert response.status==200
        assert response.read()==(folder/'sample.svg').read_bytes()
        assert (folder/'result.svg').read_bytes()==(FIXTURE/'rejected-manual.svg').read_bytes()
    finally:
        connection.close();server.shutdown();thread.join(timeout=5);server.server_close()
