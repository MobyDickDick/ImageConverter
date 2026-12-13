"""KATALOG-04 witnesses prepared for the user-run manual stages."""
from copy import deepcopy

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterDescriptionScene import (
    rebind_inherited_scene, scene_relation_report, scene_search_program,
    validate_known_geometry,
)
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, geometry


GOOD = ('<svg width="80" height="80"><polygon points="40,40 10,10 10,70"/>'
        '<polygon points="40,40 70,70 70,10"/></svg>')
BAD = GOOD.replace('40,40 70', '45,40 70')


def inherited_contact():
    parent = description_assertions(
        'Zwei Dreiecke mit gemeinsamer Spitze. Die Dreiecke sind parallel.')
    child = deepcopy(parent)
    child['description_scene'] = rebind_inherited_scene('Andere Grautöne.', child, parent)
    return parent, child


def test_inherited_contact_survives_override_and_keeps_original_evidence():
    parent, child = inherited_contact()
    relations = child['description_scene']['relations']
    assert relations and relations[0]['kind'] == 'coincident'
    evidence = relations[0]['evidence'][0]
    assert evidence['source_sha256'] == parent['description_scene']['source']['sha256']
    assert 'gemeinsamer Spitze' in evidence['text']
    validate_known_geometry(GOOD, child)
    with pytest.raises(ValueError, match='broken_relations'):
        validate_known_geometry(BAD, child)
    with pytest.raises(ValueError, match='uncompiled_relations'):
        validate_svg_assertions(GOOD, child)


def test_changed_inherited_inventory_defers_contact_instead_of_silently_dropping_it():
    parent, _ = inherited_contact()
    child = dict(parent, objects={'triangle': 3})
    scene = rebind_inherited_scene('Drei Dreiecke.', child, parent)
    assert 'inherited_coincident' in scene['uncompiled_relations']
    assert any(r['reason'] == 'changed_inherited_inventory' and r['kind'] == 'coincident'
               for r in scene['deferred_relations'])
    assert scene['translation_status'] == 'needs_review'


def test_inherited_diagonal_owner_and_group_survive_a_paint_override():
    parent = description_assertions('Ein Quadrat mit zwei Diagonalen.')
    child = deepcopy(parent)
    scene = rebind_inherited_scene('Andere Grautöne.', child, parent)
    assert len([r for r in scene['relations'] if r['kind'] == 'diagonal']) == 2
    assert all(o['owner'] == 'square_0' for o in scene['objects'] if o['kind'] == 'diagonal')
    assert scene['groups'] == parent['description_scene']['groups']
    assert not scene['deferred_relations']


def renamed_diagonal_program():
    scene = description_assertions('Ein Quadrat mit zwei Diagonalen.')['description_scene']
    fallback = dict(objects=[dict(id='frame', kind='square'),
                             dict(id='stroke_a', kind='line', role='diagonal'),
                             dict(id='stroke_b', kind='line', role='diagonal')], relations=[])
    return scene, scene_search_program(scene, fallback)


def test_search_remaps_diagonal_owners_and_relations_to_actual_program_ids():
    scene, program = renamed_diagonal_program()
    assert [r['objects'] for r in program['relations']] == [
        ['frame', 'stroke_a'], ['frame', 'stroke_b']]
    assert [o['owner'] for o in program['objects'] if o.get('role') == 'diagonal'] == ['frame', 'frame']
    assert all('evidence' not in r for r in program['relations'])
    assert scene['relations'][0]['objects'] == ['square_0', 'diagonal_0']


@pytest.mark.parametrize('width,height', [(80, 80), (120, 60)])
def test_remapped_diagonals_are_constructively_preserved_during_geometry_changes(width, height):
    _, program = renamed_diagonal_program()
    values = np.full((3, STRIDE), .5)
    values[0, :5] = [.37, .62, .43, .21, .13]
    shapes = geometry(program, values, width, height)
    for relation in program['relations']:
        parent, child = (shapes[key] for key in relation['objects'])
        np.testing.assert_allclose(child['points'], parent['points'][relation['corners']])


def test_partial_translation_reports_a_broken_known_contact_separately():
    _, assertions = inherited_contact()
    scene = assertions['description_scene']
    good = scene_relation_report(GOOD, scene)
    bad = scene_relation_report(BAD, scene)
    assert good['translation_status'] == bad['translation_status'] == 'unsupported'
    assert good['geometry_status'] == 'passed'
    assert bad['geometry_status'] == 'violated' and bad['geometry_error'] == 'broken_relations'
    assert good['svg_sha256'] != bad['svg_sha256']
    assert not good['complete_semantic_certification']


def test_ambiguous_attribute_never_erases_contact_or_claims_full_acceptance():
    scene = description_assertions('Zwei Dreiecke mit gemeinsamer Spitze.')['description_scene']
    scene['issues'].append(dict(code='unresolved_triangle_attribute_scope'))
    scene['objects'][0]['equilateral'] = True
    unchanged = deepcopy(scene)
    report = scene_relation_report(BAD, scene)
    assert report['translation_status'] == 'ambiguous'
    assert report['geometry_status'] == 'violated'
    program = scene_search_program(scene, dict(objects=[dict(id='left', kind='triangle'),
        dict(id='right', kind='triangle')], relations=[]))
    assert not any(obj['equilateral'] for obj in program['objects'])
    assert program['relations'][0]['objects'] == ['left', 'right']
    assert scene == unchanged


def test_unknown_native_encoding_is_unchecked_instead_of_declared_broken():
    scene = description_assertions('Zwei Dreiecke mit gemeinsamer Spitze.')['description_scene']
    report = scene_relation_report('<svg><circle r="10" transform="scale(2 1)"/></svg>', scene)
    assert report['geometry_status'] == 'unchecked'
    assert report['geometry_error'] == 'deformed_circle'


def test_unrecognized_curve_does_not_prove_that_its_related_object_is_absent():
    scene = description_assertions('Zwei Dreiecke mit gemeinsamer Spitze.')['description_scene']
    report = scene_relation_report('<svg><path d="M10 10 Q30 10 30 30 Z"/></svg>', scene)
    assert report['geometry_status'] == 'unchecked'
    assert report['geometry_error'] == 'missing_related_objects'


@pytest.mark.parametrize('transform', ['', 'translate(7 4) rotate(17) scale(1.2)'])
def test_inherited_contact_checks_ignore_svg_ids_and_element_order(transform):
    _, assertions = inherited_contact()
    body = ('<polygon id="second" points="40,40 70,70 70,10"/>'
            '<polygon id="first" points="40,40 10,10 10,70"/>')
    svg = '<svg><g transform="' + transform + '">' + body + '</g></svg>'
    validate_known_geometry(svg, assertions)
    with pytest.raises(ValueError, match='broken_relations'):
        validate_known_geometry(svg.replace('40,40 70', '45,40 70'), assertions)


def test_inherited_predicates_with_different_anchors_are_not_deduplicated():
    parent = description_assertions('Zwei Dreiecke mit gemeinsamer Spitze.')
    child = deepcopy(parent)
    child['primitive_program'] = dict(objects=[dict(id='a', kind='triangle'),
        dict(id='b', kind='triangle')], relations=[dict(kind='coincident', objects=['a','b'],
                                                       anchors=['center','center'])])
    scene = rebind_inherited_scene('Zwei Dreiecke.', child, parent)
    assert {tuple(r['anchors']) for r in scene['relations']} == {('center','center'), ('apex','apex')}
    assert any(issue['code'] == 'conflicting_inherited_relation' for issue in scene['issues'])
    assert scene_relation_report(GOOD, scene)['translation_status'] == 'ambiguous'


def test_gui_relation_report_binds_existing_svg_without_claiming_full_semantics(tmp_path, monkeypatch):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    path = tmp_path / 'candidate.svg'
    path.write_text(BAD, encoding='utf-8')
    report = gui.result_relation_report(path, 'Zwei Dreiecke mit gemeinsamer Spitze.')
    assert report['geometry_status'] == 'violated'
    assert report['svg_sha256'] and not report['complete_semantic_certification']


def test_retained_gui_result_keeps_its_own_relation_report(tmp_path, monkeypatch):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda *args: {'passed': True})
    previous, candidate = tmp_path / 'previous.svg', tmp_path / 'candidate.svg'
    previous.write_text(GOOD, encoding='utf-8')
    candidate.write_text(BAD, encoding='utf-8')
    job = dict(description='Zwei Dreiecke mit gemeinsamer Spitze.', result=True,
               quality='warning', conversion_policy='description_guided_v1')
    assert gui.reject_description_result(candidate, job, previous_result=previous)
    assert job['result']
    assert job['relation_check']['geometry_status'] == 'passed'
    assert job['rejected_relation_check']['geometry_status'] == 'violated'
    assert job['relation_check']['svg_sha256'] != job['rejected_relation_check']['svg_sha256']
