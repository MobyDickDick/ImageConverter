"""Prepared regressions for native template connectivity; no conversion on import."""
from pathlib import Path
from xml.etree import ElementTree as ET
import pytest
from src.imageConverterTemplateTopology import TemplateTopology

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="30" viewBox="0 0 40 30">'
       '<polygon id="upper" points="12,15 5,2 19,2" fill="silver" stroke="gray"/>'
       '<polygon id="lower" points="12,15 5,28 19,28" fill="silver" stroke="gray"/>'
       '<line id="handle" x1="12" y1="15" x2="28" y2="15" stroke="gray"/>'
       '<rect x="28" y="10" width="10" height="10" fill="none" stroke="gray"/>'
       '<line x1="28" y1="10" x2="38" y2="20" stroke="gray"/>'
       '<line x1="28" y1="20" x2="38" y2="10" stroke="gray"/></svg>')


def test_contacts_survive_shared_rotation_scale_and_changed_ids_or_order():
    root=ET.fromstring(SVG)
    group=ET.Element('{http://www.w3.org/2000/svg}g',transform='translate(2 1) rotate(12 20 15) scale(.8)')
    for node in reversed(list(root)):
        root.remove(node);node.attrib.pop('id',None);group.append(node)
    root.append(group)
    assert not TemplateTopology(SVG,40,30).error(ET.tostring(root,encoding='unicode'))


@pytest.mark.parametrize('part',['lower','handle'])
def test_detached_parts_are_rejected_even_with_identical_object_counts(part):
    root=ET.fromstring(SVG)
    root.find('.//*[@id="'+part+'"]').set('transform','translate(0 5)')
    assert TemplateTopology(SVG,40,30).error(ET.tostring(root,encoding='unicode'))=='template_topology:broken_contacts'


def test_reported_detached_export_cannot_replace_its_connected_template():
    folder=Path(__file__).parent/'fixtures/template_contacts'
    original=(folder/'reported-template.svg').read_text(encoding='utf-8')
    candidate=(folder/'reported-detached.svg').read_text(encoding='utf-8')
    guard=TemplateTopology(original,40,30)
    assert guard.shapes is not None
    assert not guard.error(original)
    assert guard.error(candidate)


def test_reported_spelling_variants_compile_both_axes_without_rewriting_labels():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,normalize_description
    text=(Path(__file__).parent/'fixtures/template_contacts/reported-description.txt').read_text(encoding='utf-8')
    scene=description_assertions(text)['description_scene']
    assert 'symmetry' not in scene['uncompiled_relations']
    assert {(a['scope'],a['direction']) for a in scene['symmetry_axes']}=={('scene','horizontal'),('kind','vertical')}
    assert '"horiziontal"' in normalize_description('Beschriftung "horiziontal".')


def test_preview_rejects_detachment_before_pixel_scores(tmp_path):
    from src import imageConverterGui as gui
    manager=gui.Jobs(tmp_path/'jobs');manager.project_directory=tmp_path/'project'
    try:
        # Use the delivery guard directly; a broken contact must fail before
        # any image comparison or independent rendering is attempted.
        folder=tmp_path/'jobs'/'case';folder.mkdir()
        manager.jobs['case']=dict(id='case',status='ready')
        reference=folder/'sample.svg';reference.write_text(SVG)
        candidate=folder/'live-preview.svg'
        candidate.write_text(SVG.replace('id="lower"','id="lower" transform="translate(0 5)"'))
        assert not manager.preview_improves_reference(dict(id='case',width=40,height=30),candidate,reference)
    finally: manager.close()


@pytest.mark.parametrize('selection',[dict(use_current_svg=True),dict(use_current_svg=False,sample_origin='Geladene Vorlage')])
def test_old_worker_report_cannot_deliver_a_detached_template(tmp_path,monkeypatch,selection):
    import json
    from src import imageConverterGui as gui
    (tmp_path/'output').mkdir()
    reference=tmp_path/'sample.svg';reference.write_text(SVG)
    output=tmp_path/'output/refined.svg'
    output.write_text(SVG.replace('id="lower"','id="lower" transform="translate(0 5)"'))
    output.with_suffix('.json').write_text(json.dumps(dict(result=True,passed=True,improved=True)))
    monkeypatch.setattr(gui,'contain_result',lambda *a:None)
    monkeypatch.setattr(gui,'reject_description_result',lambda *a,**k:False)
    monkeypatch.setattr(gui,'result_description_error',lambda *a:'')
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *a:dict(passed=True))
    job=dict(width=40,height=30,sample=True,description='',**selection)
    gui.collect_sample_result(tmp_path,job,0)
    assert (tmp_path/'result.svg').read_bytes()==reference.read_bytes()
    assert job['quality']=='warning'
    assert job['sample_report']['stop_reason']=='template_contacts_retained'
    assert job['sample_report']['rejected_template_topology']=='template_topology:broken_contacts'


@pytest.mark.parametrize('job,expected',[
    (dict(sample=True,sample_origin='Geladene Vorlage',use_current_svg=False),True),
    (dict(sample=True,sample_explicit=True,use_current_svg=False),True),
    (dict(sample=True,sample_pending=True,use_current_svg=False),True),
    (dict(sample=True,sample_origin='Vorhandenes SVG',use_current_svg=False),False),
    (dict(sample=True,use_current_svg=True),True),
    (dict(sample=True,sample_explicit=True,sample_disabled=True),False),
    (dict(sample=False,sample_explicit=True),False),
])
def test_template_selection_does_not_confuse_upload_with_automatic_reuse(job,expected):
    from src.imageConverterGui import sample_reference_active
    assert sample_reference_active(job) is expected


def test_reported_connector_must_not_extend_into_the_crossed_panel():
    folder=Path(__file__).parent/'fixtures/template_connector'
    original=(folder/'template.svg').read_text(encoding='utf-8')
    candidate=(folder/'overdrawn.svg').read_text(encoding='utf-8')
    guard=TemplateTopology(original,65,50)
    assert guard.shapes is not None
    assert not guard.error(original)
    assert guard.error(candidate)


def test_connected_handle_cannot_end_inside_panel_with_same_contacts():
    original=SVG.replace('x2="28" y2="15"','x2="28" y2="15"')
    candidate=original.replace('x2="28" y2="15"','x2="33" y2="15"')
    assert TemplateTopology(original,40,30).error(candidate)


def test_connector_may_change_length_while_keeping_its_boundary_attachment():
    original=SVG
    candidate=SVG.replace('x2="28" y2="15"','x2="27.8" y2="15"')
    assert not TemplateTopology(original,40,30).error(candidate)
