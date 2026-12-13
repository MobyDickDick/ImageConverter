"""Prepared regressions for a medium template adapted to a small raster."""
from pathlib import Path
import shutil
from xml.etree import ElementTree as ET

import pytest

from src import imageConverterGui as gui
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_search_inventory
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry, mentions

FIXTURE=Path(__file__).parent/'fixtures/template_size_adaptation'


def test_reported_description_counts_diagonals_and_does_not_draw_its_axis():
    text=(FIXTURE/'description.txt').read_text(encoding='utf-8')
    assertions=description_assertions(text)
    assert assertions['objects']==dict(triangle=2,square=1,line=1,diagonal=2)
    assert len([m for m in mentions(text) if m['kind']=='line'])==1
    validate_search_inventory((FIXTURE/'template.svg').read_text(encoding='utf-8'),assertions)
    # The saved raster improvement is deliberately NOT a valid square: its
    # independent width/height changes deformed the named parent. Reject it.
    with pytest.raises(ValueError,match='unexpected_described_objects'):
        validate_search_inventory((FIXTURE/'improved.svg').read_text(encoding='utf-8'),assertions)


@pytest.mark.parametrize('axis',['horizontalen','vertikalen'])
def test_abstract_axis_is_not_an_additional_line_but_explicit_line_remains(axis):
    text=f'Ein Quadrat mit einem grauen Rand und dunkelgrau gezeichneten Diagonalen. Eine graue Linie. Die Form ist symmetrisch bezüglich einer {axis} Linie.'
    assert description_assertions(text)['objects']==dict(square=1,line=1,diagonal=2)


def test_existing_improvement_survives_gui_selection_for_small_target(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    manager=gui.Jobs(tmp_path/'jobs')
    try:
        description=(FIXTURE/'description.txt').read_text(encoding='utf-8')
        job=dict(id='case',name='anonymous.jpg',width=25,height=20,status='done',result=True,
                 quality='warning',sample=True,sample_explicit=True,use_current_svg=True,
                 profile='explore5',conversion_policy='description_guided_v1',description=description)
        manager.jobs['case']=job
        folder=manager.folder('case');folder.mkdir()
        for source,dest in [('source.png','source.png'),('template.svg','sample.svg'),
                            ('template.svg','result.svg'),('improved.svg','live-preview.svg')]:
            shutil.copyfile(FIXTURE/source,folder/dest)
        from src.imageConverterSample import render_svg
        from PIL import Image
        # Independent valid small scene. The positive selection contract must
        # not accidentally certify the malformed historical worker candidate.
        valid=('<svg xmlns="http://www.w3.org/2000/svg" width="25" height="20">'
               '<polygon points="6,10 2,1 10,1" fill="silver" stroke="gray"/>'
               '<polygon points="6,10 2,19 10,19" fill="silver" stroke="gray"/>'
               '<line x1="6" y1="10" x2="15" y2="10" stroke="gray"/>'
               '<rect x="15" y="6" width="8" height="8" fill="white" stroke="gray"/>'
               '<line x1="15" y1="6" x2="23" y2="14" stroke="gray"/>'
               '<line x1="15" y1="14" x2="23" y2="6" stroke="gray"/></svg>')
        root=ET.fromstring(valid)
        group=ET.Element('{http://www.w3.org/2000/svg}g',transform='translate(.5 0)')
        for node in list(root):root.remove(node);group.append(node)
        root.append(group)
        baseline=ET.tostring(root,encoding='unicode')
        (folder/'sample.svg').write_text(baseline,encoding='utf-8')
        (folder/'result.svg').write_text(baseline,encoding='utf-8')
        (folder/'live-preview.svg').write_text(valid,encoding='utf-8')
        Image.fromarray(render_svg(valid,25,20)).save(folder/'source.png')
        original=(folder/'sample.svg').read_bytes()
        candidate=(folder/'live-preview.svg').read_bytes()
        assert original!=candidate
        assert not TemplateTopology(original.decode('utf-8'),25,20).error(candidate.decode('utf-8'))
        assert not gui.result_inventory_error(folder/'live-preview.svg',description)
        assert not gui.result_known_geometry_error(folder/'live-preview.svg',description)
        assert manager.preview_improves_reference(job,folder/'live-preview.svg',folder/'sample.svg')
        gui.retain_best_preview(folder,job)
        delivered=(folder/'result.svg').read_bytes()
        assert delivered==(folder/'live-preview.svg').read_bytes()
        # Publication normalizes the candidate's XML and contains its canvas.
        # Require the same geometry/paint, allowing only the documented root
        # overflow attribute and equivalent XML serialization.
        expected=ET.fromstring(candidate)
        expected.set('overflow','hidden')
        assert ET.canonicalize(delivered.decode('utf-8'))==ET.canonicalize(
            ET.tostring(expected,encoding='unicode'))
        assert (folder/'sample.svg').read_bytes()==original
        # Unsupported language remains an honest warning, not a reason to
        # suppress an independently improving native draft.
        assert job['quality']=='warning' and job['retained_preview']
        assert manager.export_file('case')==folder/'result.svg'
    finally:
        manager.close()


def test_connector_can_be_shortened_from_existing_interior_to_panel_boundary():
    base='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"><rect x="20" y="10" width="10" height="10" fill="white" stroke="gray"/><line x1="5" y1="15" x2="25" y2="15" stroke="gray"/></svg>'
    repaired=base.replace('x2="25"','x2="20"')
    assert not TemplateTopology(base,40,30).error(repaired)


def test_hidden_underlap_can_shorten_but_cannot_become_visible_overdraw():
    base='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"><line x1="5" y1="15" x2="25" y2="15" stroke="gray"/><rect x="20" y="10" width="10" height="10" fill="white" stroke="gray"/></svg>'
    guard=TemplateTopology(base,40,30)
    assert not guard.error(base.replace('x2="25"','x2="20"'))
    root=ET.fromstring(base);line=root[0];root.remove(line);root.append(line)
    assert guard.error(ET.tostring(root,encoding='unicode'))


def test_translucent_panel_does_not_hide_an_intruding_connector():
    base='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"><line x1="5" y1="15" x2="20" y2="15" stroke="gray"/><rect x="20" y="10" width="10" height="10" fill="white" fill-opacity="0.5" stroke="gray"/></svg>'
    assert TemplateTopology(base,40,30).error(base.replace('x2="20"','x2="25"'))


def test_shortening_under_a_crossed_panel_does_not_lose_phantom_contacts():
    base='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30"><line x1="5" y1="15" x2="25" y2="15" stroke="gray"/><rect x="20" y="10" width="10" height="10" fill="white" stroke="gray"/><line x1="20" y1="10" x2="30" y2="20" stroke="gray"/><line x1="20" y1="20" x2="30" y2="10" stroke="gray"/></svg>'
    assert not TemplateTopology(base,40,30).error(base.replace('x2="25"','x2="20"'))


@pytest.mark.parametrize('text',[
    'Ein Quadrat ohne Rand und ohne Diagonalen.',
    'Ein Quadrat mit grauem Rand und ohne Diagonalen.',
])
def test_negative_component_claim_does_not_authorize_extra_diagonals(text):
    assert not description_assertions(text)['objects'].get('diagonal')
