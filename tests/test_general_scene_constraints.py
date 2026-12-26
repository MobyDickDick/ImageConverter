"""Prepared geometric/raster witnesses; no catalogue image or hanging test."""
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.imageConverterDraftSearch import declared_program, candidate_rank, validate_proposal_geometry
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,geometry,program_svg
from src.iCCModules.imageCompositeConverterSceneConstraints import anchor,constraint_variants
from src.iCCModules.imageCompositeConverterRegionalFit import edge_evidence,regional_fit
from src.iCCModules.imageCompositeConverterRepresentation import validate_object_limits


DESCRIPTION = ('Oben zwei gleichschenklige Dreiecke, deren Spitzen sich berühren. '
               'Unten ein Quadrat mit beiden Diagonalen. '
               'Oben am Quadrat befindet sich eine vertikale Linie. '
               'Die Form ist symmetrisch bezüglich einer vertikalen Symmetrieachse.')


def test_complete_inventory_and_axis_are_shared_without_a_motif_or_filename():
    assertions = description_assertions(DESCRIPTION)
    program = declared_program(DESCRIPTION)
    assert assertions['objects'] == {'triangle':2,'square':1,'diagonal':2,'line':1}
    assert len(program['objects']) == 6
    assert program['relation_support'] == 'bounded'
    assert [a['direction'] for a in program['symmetry_axes']] == ['vertical']
    assert sum(r['kind']=='diagonal' for r in program['relations']) == 2


def test_negated_text_claim_does_not_negate_a_positive_geometry_axis():
    text = 'Ein Quadrat. Die Form ist vertikal symmetrisch und enthält keine Schriftzeichen.'
    program = declared_program(text)
    assert len(program['symmetry_axes'])==1
    assert program['relation_support']=='bounded'
    validate_svg_assertions(program_svg(program,np.full((1,STRIDE),.5),100,100),description_assertions(text))


@pytest.mark.parametrize('direction',['horizontal','vertikal'])
@pytest.mark.parametrize('exception',[
    'bis auf den Farbverlauf in den Dreiecken',
    'abgesehen von der Farbe der Dreiecke',
    'mit Ausnahme von der Transparenz der Dreiecke',
])
def test_paint_exception_does_not_turn_scene_symmetry_into_a_local_shape_claim(direction,exception):
    text = f'Zwei Dreiecke und ein Quadrat. Die Form ist ({exception}) {direction} symmetrisch.'
    assertions = description_assertions(text)
    program = declared_program(text)
    axis = 'horizontal' if direction=='horizontal' else 'vertical'
    assert program['relation_support']=='bounded'
    assert [a['direction'] for a in program['symmetry_axes']]==[axis]
    evidence = program['symmetry_axes'][0]['evidence'][0]
    assert exception in evidence['text']
    assert text[evidence['start']:evidence['end']]==evidence['text']
    values = np.full((3,STRIDE),.4)
    values[0,6:9] = [1,0,0]; values[1,6:9] = [0,0,1]
    validate_svg_assertions(program_svg(program,values,140,110),assertions)
    from src.imageConverterGui import continuous_scene_program
    assert continuous_scene_program(text) is not None


def test_paint_exception_still_rejects_native_geometry_with_a_broken_horizontal_axis():
    text = ('Zwei Dreiecke. Die Form ist (bis auf den Farbverlauf in den Dreiecken) '
            'horizontal symmetrisch.')
    good = ('<svg><polygon points="40,50 10,20 70,20" fill="red"/>'
            '<polygon points="40,50 70,80 10,80" fill="blue"/></svg>')
    assertions = description_assertions(text)
    validate_svg_assertions(good,assertions)
    broken = good.replace('70,80','75,80')
    with pytest.raises(ValueError,match='horizontal_symmetry'):
        validate_svg_assertions(broken,assertions)


@pytest.mark.parametrize('claim',[
    'Die Dreiecke sind (bis auf den Farbverlauf in den Dreiecken) horizontal symmetrisch.',
    'Die Form ist (bis auf die Lage der Dreiecke mit Farbverlauf) horizontal symmetrisch.',
])
def test_local_scope_and_geometric_exceptions_are_not_promoted_to_global_symmetry(claim):
    assertions = description_assertions('Zwei Dreiecke und ein Quadrat. '+claim)
    assert assertions['description_scene']['symmetry_axes']==[]
    assert 'symmetry' in assertions['description_scene']['uncompiled_relations']


@pytest.mark.parametrize('seed',range(12))
def test_pose_and_size_mutations_preserve_mirror_contact_and_owned_diagonals(seed):
    program = declared_program(DESCRIPTION)
    values = np.random.default_rng(seed).uniform(.15,.8,(len(program['objects']),STRIDE))
    shapes = geometry(program,values,120,160)
    np.testing.assert_allclose(shapes['triangle_0']['points'][0],shapes['triangle_1']['points'][0],atol=1e-9)
    np.testing.assert_allclose(shapes['diagonal_0']['points'],shapes['square_0']['points'][[0,2]])
    np.testing.assert_allclose(shapes['diagonal_1']['points'],shapes['square_0']['points'][[1,3]])
    np.testing.assert_allclose(anchor(shapes['square_0'],'top'),anchor(shapes['line_0'],'nearest_top'),atol=1e-9)
    svg = program_svg(program,values,120,160)
    validate_svg_assertions(svg,description_assertions(DESCRIPTION))


def test_native_end_check_rejects_broken_symmetry_without_trusting_svg_markers():
    description = 'Zwei Dreiecke mit gemeinsamer Spitze. Die Form ist vertikal symmetrisch.'
    body = ('<polygon points="60,50 20,20 20,80" fill="red"/>'
            '<polygon points="60,50 100,80 100,20" fill="blue"/>')
    assertions = description_assertions(description)
    validate_svg_assertions('<svg>'+body+'</svg>',assertions)
    root = ET.fromstring('<svg data-primitive-scene="1">'+body+'</svg>')
    # A rigid translation would keep an unspecified mirror axis (at x=62)
    # and break only the contact. Deform one vertex to isolate symmetry here.
    root[1].set('points','60,50 104,80 100,20')
    with pytest.raises(ValueError,match='symmetry'):
        validate_svg_assertions(ET.tostring(root,encoding='unicode'),assertions)


def test_mirror_geometry_does_not_copy_the_counterparts_color_or_gradient():
    program = declared_program('Zwei Dreiecke mit gemeinsamer Spitze. Die Form ist vertikal symmetrisch.')
    values = np.full((2,STRIDE),.5)
    values[0,6:9] = [1,0,0]; values[1,6:9] = [0,0,1]
    values[0,12:15] = [1,1,1]; values[1,12:15] = [0,1,0]
    values[:,15] = 1.
    shapes = geometry(program,values,100,100)
    np.testing.assert_array_equal(shapes['triangle_0']['paint'],values[0,6:])
    np.testing.assert_array_equal(shapes['triangle_1']['paint'],values[1,6:])
    validate_svg_assertions(program_svg(program,values,100,100),description_assertions(
        'Zwei Dreiecke mit gemeinsamer Spitze. Die Form ist vertikal symmetrisch.'))


def test_independent_symmetric_objects_can_stand_on_the_axis_instead_of_forming_a_pair():
    description = 'Zwei Quadrate. Die Form ist vertikal symmetrisch.'
    programs = constraint_variants(declared_program(description))
    assert len(programs) == 2
    on_axis = next(p for p in programs if all(len(g)==1 for g in p['symmetry_groups']))
    values = np.full((2,STRIDE),.3); values[0,1] = .2; values[1,1] = .8
    shapes = geometry(on_axis,values,100,100)
    assert abs(shapes['square_0']['center'][1]-shapes['square_1']['center'][1])>40
    validate_svg_assertions(program_svg(on_axis,values,100,100),description_assertions(description))


def test_horizontal_axis_and_rotated_ellipses_use_native_geometry():
    text = 'Zwei Ellipsen und ein Rechteck. Die Anordnung ist horizontal symmetrisch.'
    program = declared_program(text)
    values = np.random.default_rng(41).uniform(.15,.8,(3,STRIDE))
    validate_svg_assertions(program_svg(program,values,140,100),description_assertions(text))


def test_diagonals_on_the_axis_keep_independent_widths_when_each_is_self_symmetric():
    text = 'Ein Quadrat mit beiden Diagonalen. Die Form ist vertikal symmetrisch.'
    program = declared_program(text)
    values = np.full((3,STRIDE),.5)
    values[0,4] = .125
    values[1,5] = .2; values[2,5] = .7
    shapes = geometry(program,values,120,120)
    assert shapes['diagonal_0']['stroke'] != shapes['diagonal_1']['stroke']
    validate_svg_assertions(program_svg(program,values,120,120),description_assertions(text))


@pytest.mark.parametrize('angle',[0,45,90])
def test_diagonal_inventory_uses_parent_corners_instead_of_absolute_image_angle(angle):
    svg = (f'<svg><g transform="rotate({angle} 40 40)">'
           '<rect x="20" y="20" width="40" height="40" fill="none" stroke="gray"/>'
           '<line x1="20" y1="20" x2="60" y2="60" stroke="gray"/>'
           '<line x1="60" y1="20" x2="20" y2="60" stroke="gray"/>'
           '<line x1="40" y1="0" x2="40" y2="20" stroke="gray"/>'
           '</g></svg>')
    validate_object_limits(svg,dict(square=1,diagonal=2,line=1))


@pytest.mark.parametrize('claim',[
    'Die Form ist bezüglich einer schrägen Achse symmetrisch.',
    'Die Form ist horizontal und vertikal symmetrisch.',
    'Die vertikale Symmetrieachse liegt bei 40 Prozent der Bildbreite.',
])
def test_unimplemented_axis_scope_is_reported_instead_of_accepted(claim):
    assertions = description_assertions('Ein Rechteck. '+claim)
    assert 'symmetry' in assertions['description_scene']['uncompiled_relations']
    with pytest.raises(ValueError,match='uncompiled_relations'):
        validate_svg_assertions('<svg><rect width="20" height="30"/></svg>',assertions)


def test_regional_boundary_support_rejects_an_oversized_square():
    reference = np.full((128,128,3),255,dtype='uint8')
    cv2.rectangle(reference,(42,78),(82,118),(90,90,90),2)
    correct = '<svg width="128" height="128"><rect x="42" y="78" width="40" height="40" fill="none" stroke="gray" stroke-width="2"/></svg>'
    damaged = '<svg width="128" height="128"><rect x="12" y="12" width="100" height="100" fill="none" stroke="gray" stroke-width="2"/></svg>'
    output = np.full_like(reference,255)
    cv2.rectangle(output,(12,12),(112,112),(90,90,90),2)
    evidence = edge_evidence(reference)
    good = regional_fit(evidence,reference,correct)
    bad = regional_fit(evidence,output,damaged)
    assert good['passed'] and good['objects'] and good['loss'] == 0
    assert not bad['passed'] and bad['loss']>good['loss']


def test_regional_support_maps_viewbox_coordinates_to_the_actual_source_viewport():
    reference = np.full((100,100,3),255,dtype='uint8')
    cv2.rectangle(reference,(20,30),(60,70),(80,80,80),2)
    svg = ('<svg width="100" height="100" viewBox="0 0 200 200">'
           '<rect width="200" height="200" fill="white"/>'
           '<rect x="40" y="60" width="80" height="80" fill="none" stroke="gray" stroke-width="4"/></svg>')
    result = regional_fit(edge_evidence(reference),reference,svg)
    assert result['passed'] and len(result['objects'])==1
    np.testing.assert_allclose(result['objects'][0]['bounds'],[[20,30],[60,70]])


def test_missing_or_extra_strokes_cannot_be_ranked_as_complete_geometry():
    text = 'Ein Quadrat mit beiden Diagonalen.'
    good = ('<svg><rect x="10" y="10" width="30" height="30" fill="none" stroke="gray"/>'
            '<line x1="10" y1="10" x2="40" y2="40" stroke="gray"/>'
            '<line x1="40" y1="10" x2="10" y2="40" stroke="gray"/></svg>')
    assertions = description_assertions(text)
    quality = dict(passed=True,normalized_mse=0.,edge_alignment=1.,foreground_iou=1.)
    correct = candidate_rank(good,quality,assertions)
    missing = good.replace('<line x1="40" y1="10" x2="10" y2="40" stroke="gray"/>','')
    extra = good.replace('</svg>','<line x1="4" y1="7" x2="5" y2="8" stroke="gray"/></svg>')
    assert correct<candidate_rank(missing,quality,assertions)
    assert correct<candidate_rank(extra,quality,assertions)


def test_paint_can_improve_without_sacrificing_exact_geometry_or_final_style_checks():
    text = 'Zwei Dreiecke mit gemeinsamer Spitze. Beide Dreiecke haben gleich breite Ränder.'
    assertions = description_assertions(text)
    svg = ('<svg><polygon points="40,40 10,10 10,70" fill="none" stroke="gray" stroke-width="1"/>'
           '<polygon points="40,40 70,70 70,10" fill="none" stroke="gray" stroke-width="4"/></svg>')
    # A declared equality is part of the shared contract, including proposals.
    # Project dependent widths before evaluating a changed free parameter.
    with pytest.raises(ValueError,match='scoped_paint:unequal_borders'):
        validate_proposal_geometry(svg,assertions)
    with pytest.raises(ValueError,match='scoped_paint:unequal_borders'):
        validate_svg_assertions(svg,assertions)
    from src.imageConverterDraftSearch import constrain_search_proposal
    projected,_=constrain_search_proposal(svg,declared_program(text),assertions,100,100)
    validate_proposal_geometry(projected,assertions)
    validate_svg_assertions(projected,assertions)


def test_selected_four_minute_budget_is_passed_to_the_continuous_worker(monkeypatch,tmp_path):
    from src import imageConverterGui as gui
    assert gui.continuous_scene_program(DESCRIPTION) is not None
    monkeypatch.setattr(gui,'time',SimpleNamespace(monotonic=lambda:100.,time=lambda:1000.))
    maximum = gui.PROFILES['thorough'][1]
    command = gui.geometric_search_command(tmp_path,dict(search_seed=71),100.+maximum)
    assert maximum == 240
    assert command[command.index('--deadline')+1] == '1240.0'
    assert command[command.index('--seed')+1] == '71'


def test_gui_and_cli_share_feature_dispatch_and_keep_existing_simple_model_routes():
    from src.imageConverterGui import continuous_scene_program
    from src.iCCModules.imageCompositeConverterSceneConstraints import continuous_program
    assert continuous_scene_program(DESCRIPTION) == continuous_program(DESCRIPTION)
    assert continuous_program('Eine Kelle mit Griff nach rechts.') is None


def test_triangle_group_axis_is_checked_without_reflecting_the_left_circle():
    description = ('Ein Kreis und eine Linie. Zwei gleichschenklige Dreiecke. '
                   'Die Form ist symmetrisch in Bezug auf eine horizontale Symmetrieachse. '
                   'Die Dreiecke sind symmetrisch in Bezug auf eine vertikale Symmetrieachse.')
    assertions = description_assertions(description)
    scene = assertions['description_scene']
    assert 'symmetry' not in scene['uncompiled_relations']
    assert [(a['scope'],a['direction']) for a in scene['symmetry_axes']] == [
        ('scene','horizontal'),('kind','vertical')]
    # Circle and handle deliberately lie outside the triangles' vertical axis.
    svg = ('<svg><circle cx="20" cy="50" r="10"/>'
           '<line x1="30" y1="50" x2="60" y2="50" stroke="black"/>'
           '<polygon points="60,50 50,20 70,20"/>'
           '<polygon points="60,50 50,80 70,80"/></svg>')
    validate_svg_assertions(svg,assertions)
    # Preserve the horizontal scene mirror while breaking the group mirror.
    broken = svg.replace('70,20','75,20').replace('70,80','75,80')
    with pytest.raises(ValueError,match='symmetry'):
        validate_svg_assertions(broken,assertions)


def test_reported_small_template_has_no_uncompiled_symmetry_claim():
    from pathlib import Path
    from src.imageConverterSample import prepare_sample
    root = Path(__file__).resolve().parents[1]
    description = next(node.get('beschreibung') for node in ET.parse(
        root/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild')
        if node.text=='AC0204_S.jpg')
    assertions = description_assertions(description)
    assert 'symmetry' not in assertions['description_scene']['uncompiled_relations']
    svg = prepare_sample((root/'artifacts/samples/AC0204_S.svg').read_bytes(),25,20)
    # The hand-edited template can still need geometric refinement. It must
    # reach native geometry validation rather than an untranslated claim.
    try:
        validate_svg_assertions(svg,assertions)
    except ValueError as exc:
        assert 'uncompiled_relations:symmetry' not in str(exc)


def test_scoped_triangle_axis_is_preserved_by_native_proposals():
    text = ('Ein Kreis und eine Linie. Zwei gleichschenklige Dreiecke. '
            'Die Form ist symmetrisch in Bezug auf eine horizontale Symmetrieachse. '
            'Die Dreiecke sind symmetrisch in Bezug auf eine vertikale Symmetrieachse.')
    program = declared_program(text)
    values = np.full((4,STRIDE),.5)
    # Keep the circle to the left of the triangle group.
    values[0,0]=.2
    values[2,0]=.7; values[3,0]=.8
    values[2,1]=.25; values[3,1]=.75
    svg = program_svg(program,values,120,100)
    validate_svg_assertions(svg,description_assertions(text))
