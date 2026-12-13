"""Real AC0202 editor SVG: pixel improvements cannot move a connector inside a panel."""
from pathlib import Path
import shutil
import pytest
from src import imageConverterGui as gui
from src.imageConverterTemplateTopology import TemplateTopology

FIXTURE=Path(__file__).parent/'fixtures/template_connector'


@pytest.mark.parametrize('reuse',[True,False])
def test_real_saved_candidate_cannot_replace_boundary_connected_template(tmp_path,monkeypatch,reuse):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    manager=gui.Jobs(tmp_path/'jobs')
    try:
        job=dict(id='case',name='anonymous.jpg',status='done',result=True,quality='warning',
                 width=65,height=50,sample=True,sample_explicit=True,use_current_svg=reuse,
                 conversion_policy='description_guided_v1',description='',profile='explore5')
        manager.jobs['case']=job
        folder=manager.folder('case');folder.mkdir()
        for source,dest in [('source.png','source.png'),('template.svg','sample.svg'),
                            ('overdrawn.svg','result.svg'),('overdrawn.svg','live-preview.svg')]:
            shutil.copyfile(FIXTURE/source,folder/dest)
        original=(folder/'sample.svg').read_bytes()
        # The reported fault really wins the old raster score; the structural
        # guard must be decisive, rather than relying on a mocked bad score.
        old=gui.saved_svg_quality(folder/'source.png',folder/'sample.svg')
        bad=gui.saved_svg_quality(folder/'source.png',folder/'result.svg')
        assert bad['normalized_mse']<old['normalized_mse']
        assert not manager.preview_improves_reference(job,folder/'result.svg',folder/'sample.svg')
        assert manager.preview_file('case')==folder/'sample.svg'
        assert manager.export_file('case')==folder/'sample.svg'
        gui.retain_best_preview(folder,job)
        assert (folder/'result.svg').read_bytes()==original
        assert job['retained_start'] and job['quality']=='warning'
    finally:
        manager.close()


def test_actual_template_can_move_as_a_whole_without_losing_attachments():
    from xml.etree import ElementTree as ET
    svg=(FIXTURE/'template.svg').read_text(encoding='utf-8')
    root=ET.fromstring(svg)
    group=ET.Element('{http://www.w3.org/2000/svg}g',transform='translate(1 2) rotate(7) scale(.9)')
    for node in list(root):
        if node.tag.rsplit('}',1)[-1]!='defs':
            root.remove(node);group.append(node)
    root.append(group)
    assert not TemplateTopology(svg,65,50).error(ET.tostring(root,encoding='unicode'))
