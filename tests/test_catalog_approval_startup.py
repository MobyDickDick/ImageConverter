"""A restart preserves current human approvals without repeating measurements."""
import copy
import hashlib
import json
import shutil
import pytest
from src.imageConverterCatalog import CatalogQuality
from src.imageConverterCatalogUpdates import CatalogUpdates
from src import imageConverterGui as gui
from tools import build_catalog_inventory as inventory
from test_catalog_quality_server import catalog
from test_catalog_updates import manual, wait_until
from test_catalog_inventory import SVG, quality


def admitted(catalog, manual, monkeypatch):
    jobs, old = manual
    old['quality'] = 'warning'
    jobs.project_directory = catalog.root/'artifacts/converted_images'
    attached = jobs.attach_sample(old['id'], 'handmade.svg', SVG.encode())
    job = jobs.jobs[attached['id']]
    monkeypatch.setattr(inventory.QualityWorker,'measure',lambda *a: quality(False))
    jobs.approve(job['id'],'sample')
    service = CatalogUpdates(catalog,jobs)
    try:
        wait_until(lambda:job.get('catalog_update',{}).get('status')=='done')
    finally:service.close()
    path = jobs.approved_svg(job)
    return jobs,job,path,json.loads((path.parent/'current.json').read_text())


def test_restart_reuses_durable_approval_without_saves_or_measurements(catalog,manual,monkeypatch):
    jobs,job,path,approval=admitted(catalog,manual,monkeypatch)
    for index in range(20):
        identity=f'{index+1:032x}'
        folder=jobs.directory/identity;folder.mkdir()
        shutil.copyfile(jobs.folder(job['id'])/'source.png',folder/'source.png')
        jobs.jobs[identity]=dict(job,id=identity)
    files=[catalog.directory/'manual_acceptances.json',catalog.directory/'manual_candidates.json',
           path,path.parent/'current.json']
    before={p:p.read_bytes() for p in files}
    restored=CatalogQuality(catalog.root,catalog.directory,gui.stop_process_tree)
    def forbidden(*a,**kw):raise AssertionError('A current approval must not be requeued, saved or measured')
    monkeypatch.setattr(inventory.QualityWorker,'measure',forbidden)
    monkeypatch.setattr(jobs,'save',forbidden)
    original_payload=restored.payload
    monkeypatch.setattr(restored,'payload',forbidden)
    calls=[];matches=restored._acceptance_matches
    monkeypatch.setattr(restored,'_acceptance_matches',lambda *a:(calls.append(1),matches(*a))[1])
    service=CatalogUpdates(restored,jobs)
    try:
        assert service.pending.empty()
        assert len(calls)==1
        assert before=={p:p.read_bytes() for p in files}
    finally:
        service.close()
        monkeypatch.setattr(restored,'payload',original_payload)
        restored.close()


@pytest.mark.parametrize('change',['candidate','acceptance','partial','pointer','source','svg'])
def test_changed_or_incomplete_approval_is_not_treated_as_reconciled(catalog,manual,monkeypatch,change):
    jobs,job,path,approval=admitted(catalog,manual,monkeypatch)
    original_record=copy.deepcopy(catalog.manual_acceptances)
    if change=='candidate':catalog.manual_candidates.clear()
    elif change=='acceptance':catalog.manual_acceptances.clear()
    elif change=='partial':catalog.manual_acceptances[job['name']].pop('image_sha256')
    elif change=='pointer':
        approval=dict(approval,approved_at=approval['approved_at']+1)
        (path.parent/'current.json').write_text(json.dumps(approval))
    elif change=='source':
        source=catalog.root/catalog.manual_acceptances[job['name']]['source_paths'][0]
        source.write_bytes(source.read_bytes()+b'changed')
    else:path.write_text(SVG.replace('#555','#444'))
    try:
        assert not catalog.single_approval_recorded(job['name'],approval)
    finally:
        catalog.manual_acceptances=original_record


def test_restart_catches_up_missing_record_and_keeps_human_approval(catalog,manual,monkeypatch):
    jobs,job,path,approval=admitted(catalog,manual,monkeypatch)
    catalog.manual_acceptances.clear()
    pointer=(path.parent/'current.json').read_bytes()
    measured=[]
    monkeypatch.setattr(inventory.QualityWorker,'measure',lambda *a:(measured.append(1),quality(False))[1])
    service=CatalogUpdates(catalog,jobs)
    try:
        wait_until(lambda:job.get('catalog_update',{}).get('status')=='done')
        assert measured==[1]
        assert catalog.single_approval_recorded(job['name'],approval)
        assert (path.parent/'current.json').read_bytes()==pointer
        assert catalog.payload()['rows'][0]['status']=='manual_pass'
    finally:service.close()
