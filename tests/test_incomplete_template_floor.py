"""Prepared regressions for explicit templates beyond the parsed inventory."""
from pathlib import Path
import numpy as np
import pytest
from PIL import Image
from src import imageConverterGui as gui
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry

FIXTURE=Path(__file__).parent/'fixtures/incomplete_template'
ORIGINAL=(FIXTURE/'template.svg').read_text(encoding='utf-8')
COLLAPSED=(FIXTURE/'collapsed.svg').read_text(encoding='utf-8')


def test_pixel_font_size_is_valid_native_text_geometry():
    shapes=native_scene_geometry(ORIGINAL,viewport=(110,60),split_open_paths=True)
    labels=[s for s in shapes if 'text' in s['kinds']]
    assert len(labels)==1 and labels[0]['label']=='dp'
    assert np.isfinite(labels[0]['radius']) and labels[0]['radius']>0
    assert sum('line' in s['kinds'] for s in shapes)==8


@pytest.mark.parametrize('candidate',[COLLAPSED,ORIGINAL.replace('>dp<','>xx<')])
def test_template_cannot_lose_its_open_linework_or_change_its_label(candidate):
    guard=TemplateTopology(ORIGINAL,110,60)
    assert guard.shapes is not None
    assert not guard.error(ORIGINAL)
    assert guard.error(candidate)


def setup_job(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    monkeypatch.setattr(gui,'contain_result',lambda *a:None)
    monkeypatch.setattr(gui,'result_inventory_error',lambda path,*a,**k:
        'unexpected_described_objects' if path.name=='sample.svg' else '')
    monkeypatch.setattr(gui,'result_description_error',lambda path,*a:
        'unexpected_described_objects' if path.name=='sample.svg' else '')
    monkeypatch.setattr(gui,'result_known_geometry_error',lambda *a:'')
    baseline=dict(passed=False,normalized_mse=.01,foreground_mse=.04,
        foreground_iou=.6,edge_alignment=.8,observed_foreground_pixels=20,output_foreground_pixels=20)
    better=dict(baseline,passed=True,normalized_mse=.005,foreground_mse=.02,foreground_iou=.9,edge_alignment=.9)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda source,path:baseline if path.name=='sample.svg' else better)
    import src.imageConverterPreview as preview
    monkeypatch.setattr(preview,'standards_quality',lambda *a:better)
    manager=gui.Jobs(tmp_path/'jobs')
    job=dict(id='case',name='anonymous.jpg',status='done',result=True,quality='warning',width=110,height=60,
        sample=True,sample_explicit=True,use_current_svg=True,profile='explore5',
        conversion_policy='description_guided_v1',description='Ein Rechteck.')
    manager.jobs['case']=job
    folder=manager.folder('case');folder.mkdir()
    (folder/'sample.svg').write_text(ORIGINAL)
    (folder/'result.svg').write_text(COLLAPSED)
    (folder/'live-preview.svg').write_text(COLLAPSED)
    Image.new('RGB',(110,60),'white').save(folder/'source.png')
    return manager,job,folder


@pytest.mark.parametrize('reuse',[True,False])
def test_final_selection_keeps_explicit_template_despite_incomplete_inventory(tmp_path,monkeypatch,reuse):
    manager,job,folder=setup_job(tmp_path,monkeypatch)
    job['use_current_svg']=reuse
    try:
        gui.retain_best_preview(folder,job)
        assert (folder/'result.svg').read_bytes()==(folder/'sample.svg').read_bytes()
        assert job['quality']=='warning' and job['retained_start']
        assert job['description_error']=='unexpected_described_objects'
    finally: manager.close()


@pytest.mark.parametrize('reuse',[True,False])
def test_preview_and_download_keep_explicit_template_despite_incomplete_inventory(tmp_path,monkeypatch,reuse):
    manager,job,folder=setup_job(tmp_path,monkeypatch)
    job['use_current_svg']=reuse
    try:
        assert manager.preview_file('case')==folder/'sample.svg'
        assert manager.export_file('case')==folder/'sample.svg'
    finally: manager.close()
