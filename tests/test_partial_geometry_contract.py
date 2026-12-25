"""Prepared subject/partial-contract witnesses; no catalogue images or workers."""
import json

import numpy as np
import pytest
from PIL import Image

from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
from src.iCCModules.imageCompositeConverterSceneConstraints import symmetry_axes,continuous_program
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,program_svg
from src.imageConverterDraftSearch import candidate_rank,validate_proposal_geometry
from src import imageConverterGui as gui

DESCRIPTION = ('Ein Kreis und zwei Linien, die etwas berühren  '
               'Die Form ist vertikal symmetrisch.')
GOOD = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
        '<circle cx="50" cy="50" r="20" fill="#ddd" stroke="gray" stroke-width="2"/>'
        '<line x1="30" y1="35" x2="30" y2="65" stroke="red" stroke-width="2"/>'
        '<line x1="70" y1="35" x2="70" y2="65" stroke="blue" stroke-width="2"/></svg>')
BAD = GOOD.replace('x1="70" y1="35" x2="70" y2="65"',
                   'x1="73" y1="35" x2="73" y2="68"')


@pytest.mark.parametrize('separator',['. ','; ','\n','  ',', ',' und '])
@pytest.mark.parametrize('direction',['vertikal','horizontal'])
def test_scene_subject_survives_missing_punctuation_and_earlier_shape_nouns(separator,direction):
    text=f'Ein Kreis und zwei Linien, die etwas berühren{separator}Die Form ist {direction} symmetrisch.'
    assertions=description_assertions(text)
    scene=assertions['description_scene']
    axis='vertical' if direction=='vertikal' else 'horizontal'
    assert [a['direction'] for a in scene['symmetry_axes']]==[axis]
    assert 'symmetry' not in scene['uncompiled_relations']
    assert 'contact' in scene['uncompiled_relations']
    evidence=scene['symmetry_axes'][0]['evidence'][0]
    assert evidence['text'].startswith('Die Form ist')
    assert text[evidence['start']:evidence['end']]==evidence['text']
    assert evidence['subject'].casefold()=='form'
    program=continuous_program(text)
    assert program is not None and program['relation_support']=='partial'
    values=np.random.default_rng(13).uniform(.2,.7,(3,STRIDE))
    svg=program_svg(program,values,120,140)
    validate_known_geometry(svg,assertions,complete_inventory=True)
    with pytest.raises(ValueError,match='uncompiled_relations'):
        validate_svg_assertions(svg,assertions)


@pytest.mark.parametrize('text',[
    'Die Form ist nicht vertikal symmetrisch.',
    'Beschriftung "Die Form ist vertikal symmetrisch".',
    'Die Form des Kreises ist vertikal symmetrisch.',
    'Die Linien sind vertikal symmetrisch.',
])
def test_negation_quotes_and_local_ownership_do_not_create_a_scene_axis(text):
    assert symmetry_axes(text,[dict(id='circle_0',kind='circle')])==[]


def test_separate_subjects_keep_known_global_and_unresolved_local_claims():
    text=('Ein Kreis und zwei Linien. Die Form ist vertikal symmetrisch '
          'und die Linien sind horizontal symmetrisch.')
    scene=description_assertions(text)['description_scene']
    assert [a['direction'] for a in scene['symmetry_axes']]==['vertical']
    assert 'symmetry' in scene['uncompiled_relations']
    statements=subject_clauses(text)
    assert any(s['scope']=='scene' and s['subject'].casefold()=='form' for s in statements)
    assert any(s['scope']=='shape' and s['subject'].casefold()=='linien' for s in statements)


def test_a_later_negated_subject_does_not_erase_an_earlier_positive_contact():
    text='Zwei Dreiecke mit gemeinsamer Spitze  Die Form ist nicht vertikal symmetrisch.'
    scene=description_assertions(text)['description_scene']
    assert any(r['kind']=='coincident' for r in scene['relations'])
    assert scene['symmetry_axes']==[]
    evidence=next(r['evidence'][0] for r in scene['relations'] if r['kind']=='coincident')
    assert 'nicht' not in evidence['text']
    assert text[evidence['start']:evidence['end']]==evidence['text']


def test_unknown_contact_does_not_disable_known_axis_or_grant_a_full_pass():
    assertions=description_assertions(DESCRIPTION)
    unchanged=json.dumps(assertions,sort_keys=True)
    validate_known_geometry(GOOD,assertions,complete_inventory=True)
    validate_proposal_geometry(GOOD,assertions,compiled_only=True)
    with pytest.raises(ValueError,match='vertical_symmetry'):
        validate_known_geometry(BAD,assertions)
    with pytest.raises(ValueError,match='uncompiled_relations'):
        validate_proposal_geometry(GOOD,assertions)
    assert json.dumps(assertions,sort_keys=True)==unchanged


def test_broken_known_geometry_cannot_win_with_better_pixel_measurements():
    assertions=description_assertions(DESCRIPTION)
    poor=dict(passed=False,normalized_mse=.3,foreground_iou=.5,edge_alignment=.5)
    perfect=dict(passed=True,normalized_mse=0.,foreground_iou=1.,edge_alignment=1.)
    assert candidate_rank(GOOD,poor,assertions)<candidate_rank(BAD,perfect,assertions)


def test_unknown_parallelism_does_not_disable_known_triangle_contact():
    text='Zwei Dreiecke mit gemeinsamer Spitze. Die Dreiecke sind parallel.'
    assertions=description_assertions(text)
    assert continuous_program(text) is not None
    good=('<svg><polygon points="40,40 10,10 10,70"/>'
          '<polygon points="40,40 70,70 70,10"/></svg>')
    validate_known_geometry(good,assertions)
    with pytest.raises(ValueError,match='broken_relations'):
        validate_known_geometry(good.replace('40,40 70','45,40 70'),assertions)
    with pytest.raises(ValueError,match='uncompiled_relations'):
        validate_svg_assertions(good,assertions)


def test_known_parent_anchor_and_direction_remain_active_with_an_unknown_extra_claim():
    text=('Ein Quadrat. Oben am Quadrat befindet sich eine vertikale Linie. '
          'Die Linie ist parallel.')
    assertions=description_assertions(text)
    good=('<svg><rect x="20" y="30" width="40" height="40" fill="none" stroke="gray"/>'
          '<line x1="40" y1="10" x2="40" y2="30" stroke="gray"/></svg>')
    validate_known_geometry(good,assertions)
    with pytest.raises(ValueError,match='broken_relations'):
        validate_known_geometry(good.replace('y2="30"','y2="25"'),assertions)
    with pytest.raises(ValueError,match='missing_related_objects'):
        validate_known_geometry(good.replace('x2="40"','x2="41"'),assertions)


@pytest.fixture
def adoption(monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    monkeypatch.setattr(gui,'contain_result',lambda *args:None)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda *args:dict(
        passed=True,normalized_mse=0.,foreground_mse=0.,foreground_iou=1.,edge_alignment=1.,
        observed_foreground_pixels=10,output_foreground_pixels=10))
    return dict(width=100,height=100,description=DESCRIPTION,result=False,quality='warning',
                profile='explore5',conversion_policy='description_guided_v1')


def adopt(folder,job,collector,svg):
    paths=dict(normal='output/converted_svgs/UPLOAD.svg',sample='output/refined.svg',
               preview='live-preview.svg',geometric='geometric-draft.svg')
    path=folder/paths[collector]
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(svg,encoding='utf-8')
    if collector=='normal':
        gui.collect_result(folder,job,0)
    elif collector=='sample':
        path.with_suffix('.json').write_text(json.dumps(dict(passed=True,result=True)))
        gui.collect_sample_result(folder,job,0)
    elif collector=='preview':
        gui.retain_best_preview(folder,job)
    else:
        gui.collect_geometric_draft(folder,job)


@pytest.mark.parametrize('reference_passed',[None,False,True])
def test_geometric_draft_reference_check_is_optional_and_never_certifies_model(tmp_path,adoption,reference_passed):
    # Missing/failed independent acceptance is legitimate for a warning draft.
    # Seed selection must not turn this metadata into a delivery requirement.
    adoption['general_search_reference_passed'] = True
    if reference_passed is not None:
        (tmp_path/'geometric-draft.json').write_text(json.dumps(dict(
            pixel_quality=dict(independent_quality=dict(passed=reference_passed)))),encoding='utf-8')
    adopt(tmp_path,adoption,'geometric',GOOD)
    assert adoption['status']=='done' and adoption['result']
    assert adoption['geometric_draft'] and adoption['quality']=='warning'
    assert adoption['general_search_reference_passed'] is (reference_passed is True)
    # This fixture deliberately has an untranslated contact claim. A warning
    # draft retains that diagnostic; optional renderer metadata cannot clear it.
    assert adoption['description_error']=='primitive_relation:description_scene:uncompiled_relations:contact'
    assert not adoption['known_geometry_error']


@pytest.mark.parametrize('collector',['normal','preview'])
def test_replacement_does_not_inherit_general_search_reference_acceptance(tmp_path,adoption,collector):
    adoption['general_search_reference_passed'] = True
    adopt(tmp_path,adoption,collector,GOOD)
    assert adoption['result']
    assert not adoption['general_search_reference_passed']


@pytest.mark.parametrize('collector',['normal','sample','preview','geometric'])
def test_result_paths_reject_known_axis_violation_even_with_perfect_pixels(tmp_path,adoption,collector):
    adopt(tmp_path,adoption,collector,BAD)
    assert not adoption['result']
    assert not (tmp_path/'result.svg').exists()


@pytest.mark.parametrize('collector',['normal','sample','preview','geometric'])
def test_result_paths_keep_known_valid_incumbent_when_new_draft_breaks_it(tmp_path,adoption,collector):
    (tmp_path/'result.svg').write_text(GOOD,encoding='utf-8')
    adoption['result']=True
    adopt(tmp_path,adoption,collector,BAD)
    assert adoption['result'] and adoption['quality']=='warning'
    assert (tmp_path/'result.svg').read_text(encoding='utf-8')==GOOD


@pytest.mark.parametrize('collector',['normal','sample','preview','geometric'])
def test_result_paths_keep_known_valid_partial_geometry_without_full_success(tmp_path,adoption,collector):
    adopt(tmp_path,adoption,collector,GOOD)
    assert adoption['result'] and adoption['quality']=='warning'
    assert not adoption.get('known_geometry_error')
    assert 'uncompiled_relations' in adoption['description_error']


def test_manual_preview_records_bad_trials_but_publishes_known_valid_partial_geometry(tmp_path,monkeypatch):
    from src import imageConverterPreview as preview
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    Image.new('RGB',(100,100),'white').save(tmp_path/'source.png')
    q=dict(passed=True,normalized_mse=0.,foreground_mse=0.,foreground_iou=1.,edge_alignment=1.)
    monkeypatch.setattr(adaptive,'vector_candidate_quality',lambda *args:dict(q))
    publisher=preview.PreviewPublisher(tmp_path/'source.png',tmp_path/'live-preview.svg',description=DESCRIPTION)
    try:
        pixels=np.full((100,100,3),128,dtype='uint8')
        publisher.consider(BAD,pixels,bgr=False)
        assert not publisher.manual_output.exists()
        publisher.consider(GOOD,pixels,bgr=False)
        assert publisher.manual_output.exists() and not publisher.output.exists()
        assert publisher.attempts.count==2
    finally:
        publisher.close()


def test_circle_attachment_accepts_the_painted_rim_and_rejects_a_gap():
    assertions = description_assertions('Kreisrunde Kelle mit Griff nach rechts.')
    svg = ('<svg width="40" height="25"><circle cx="10" cy="10" r="8" fill="#dddddd" '
           'stroke="black" stroke-width="1.4"/>'
           '<line x1="17.97" y1="10" x2="30" y2="10" stroke="black"/></svg>')
    validate_known_geometry(svg,assertions,complete_inventory=True)
    for start in ('16','20'):
        with pytest.raises(ValueError):
            validate_known_geometry(svg.replace('x1="17.97"',f'x1="{start}"'),assertions,complete_inventory=True)
    for hidden in ('stroke="none"','stroke="black" stroke-width="1.4" stroke-opacity="0"'):
        changed = svg.replace('x1="17.97"','x1="17.5"').replace('stroke="black" stroke-width="1.4"',hidden)
        with pytest.raises(ValueError):
            validate_known_geometry(changed,assertions,complete_inventory=True)


@pytest.mark.parametrize('noun,width',[('Quadrats',20),('Rechtecks',15)])
def test_shared_triangle_apex_connects_to_the_named_box_side(noun,width):
    description = ('Drei Dreiecke mit einer gemeinsamen Spitze. Von der gemeinsamen Spitze '
                   f'führt ein waagerechter Griff nach rechts zur linken Seite eines {noun}.')
    assertions = description_assertions(description)
    assert 'contact' not in assertions['description_scene']['uncompiled_relations']
    svg = ('<svg width="70" height="45"><polygon points="20,20 5,15 5,25"/>'
           '<polygon points="20,20 15,5 25,5"/><polygon points="20,20 15,35 25,35"/>'
           '<line x1="20" y1="20" x2="40" y2="20" stroke="black"/>'
           f'<rect x="40" y="10" width="{width}" height="20"/></svg>')
    validate_known_geometry(svg,assertions,complete_inventory=True)
    with pytest.raises(ValueError):
        validate_known_geometry(svg.replace('x2="40"','x2="38"'),assertions,complete_inventory=True)
