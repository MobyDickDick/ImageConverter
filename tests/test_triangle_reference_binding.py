"""Triangle direction claims retain the identity of their named subjects."""
import math

import pytest

from src.iCCModules.imageCompositeConverterDescriptionScene import description_scene, validate_scene_relations
from src.iCCModules.imageCompositeConverterSceneConstraints import orientations


def triangles(count=2):
    return [dict(id=f'triangle_{index}', kind='triangle') for index in range(count)]


@pytest.mark.parametrize('reverse', [False, True])
def test_side_references_bind_complementary_pair_independently_of_reference_order(reverse):
    claims = ['Das linke Dreieck zeigt nach oben.',
              'Das rechte Dreieck mit Spitze nach unten.']
    objects = triangles()
    issues = orientations('Zwei Dreiecke. '+ ' '.join(claims[::-1] if reverse else claims), objects)
    assert issues == []
    assert {o['side']: o['tip_direction'] for o in objects} == {
        'links': -math.pi/2, 'rechts': math.pi/2}


def test_side_reference_preserves_reversed_individual_declarations():
    objects = triangles()
    issues = orientations('Ein rechtes Dreieck und ein linkes Dreieck. '
                          'Das linke Dreieck mit Spitze nach oben. '
                          'Das rechte Dreieck mit Spitze nach unten.', objects)
    assert issues == []
    assert objects[0]['side'] == 'rechts'
    assert objects[0]['tip_direction'] == math.pi/2
    assert objects[1]['side'] == 'links'
    assert objects[1]['tip_direction'] == -math.pi/2


@pytest.mark.parametrize('text,count', [
    ('Zwei Dreiecke. Das Dreieck mit Spitze nach oben.', 2),
    ('Zwei Dreiecke. Das linke Dreieck zeigt nach oben.', 2),
    ('Drei Dreiecke. Das linke Dreieck zeigt nach oben. '
     'Das rechte Dreieck zeigt nach unten.', 3),
    ('Ein linkes Dreieck und ein linkes Dreieck. '
     'Das linke Dreieck zeigt nach oben.', 2),
])
def test_ambiguous_side_references_remain_unresolved(text, count):
    objects = triangles(count)
    issues = orientations(text, objects)
    assert any(issue['code']=='unresolved_tip_direction_scope' for issue in issues)
    assert all('tip_direction' not in obj for obj in objects)


def test_conflicting_directions_for_the_same_named_triangle_remain_an_error():
    scene = description_scene(
        'Zwei Dreiecke. Das linke Dreieck zeigt nach oben. '
        'Das rechte Dreieck zeigt nach unten. Das linke Dreieck zeigt nach unten.',
        {'objects': {'triangle': 2}})
    assert any(issue['code']=='conflicting_tip_direction' for issue in scene['issues'])


def test_quoted_side_claims_cannot_resolve_a_pair():
    objects = triangles()
    issues = orientations('Zwei Dreiecke. "Das rechte Dreieck zeigt nach unten." '
                          'Das linke Dreieck zeigt nach oben.', objects)
    assert any(issue['code']=='unresolved_tip_direction_scope' for issue in issues)
    assert all('tip_direction' not in obj for obj in objects)


def test_side_bound_directions_validate_saved_geometry_and_reject_swapped_heads():
    scene = description_scene(
        'Zwei Dreiecke. Das linke Dreieck mit Spitze nach oben. '
        'Das rechte Dreieck mit Spitze nach unten.', {'objects': {'triangle': 2}})
    assert scene['issues'] == []
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="60" height="30">'
           '<polygon points="10,0 0,20 20,20"/>'
           '<polygon points="45,20 35,0 55,0"/></svg>')
    validate_scene_relations(svg, scene)
    swapped = svg.replace('10,0 0,20 20,20', '10,20 0,0 20,0').replace(
        '45,20 35,0 55,0', '45,0 35,20 55,20')
    with pytest.raises(ValueError):
        validate_scene_relations(swapped, scene)


def test_unpunctuated_head_positions_do_not_assign_both_shafts_to_the_left():
    objects = [dict(id=f'line_{i}',kind='line') for i in range(3)]+triangles()
    text = ('zwei vertikale Striche links rot, rechts, blau, unten links Dreieck rot '
            'links Spitze nach oben, rechtes Dreieck rechts blau, Spitze nach unten, '
            'unteres Drittel rote horizontale Linie.')
    assert orientations(text,objects)==[]
    assert [obj.get('side') for obj in objects[:3]] == [None,None,None]
    assert [obj['side'] for obj in objects[3:]] == ['links','rechts']


def test_section_sides_bind_individual_occurrences_of_the_same_kind():
    objects = [dict(id=f'circle_{i}',kind='circle') for i in range(2)]
    assert orientations('Links ein Kreis, rechts ein Kreis.',objects)==[]
    assert [obj['side'] for obj in objects]==['links','rechts']


@pytest.mark.parametrize('details', [
    'Links ein blaues Dreieck mit Spitze nach oben. Rechts ein rotes Dreieck mit Spitze nach oben.',
    'Rechts ein rotes Dreieck mit Spitze nach oben. Links ein blaues Dreieck mit Spitze nach oben.',
])
def test_count_summary_keeps_named_triangle_direction_bindings(details):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
    assertions = description_assertions('Zwei Dreiecke. '+details)
    scene = assertions['description_scene']
    assert not any(issue['code']=='unresolved_tip_direction_scope' for issue in scene['issues'])
    svg = ('<svg width="100" height="60"><polygon points="25,10 15,30 35,30" fill="blue"/>'
           '<polygon points="75,10 65,30 85,30" fill="red"/></svg>')
    validate_svg_assertions(svg,assertions)
    with pytest.raises(ValueError):
        validate_svg_assertions(svg.replace('25,10','25,40'),assertions)


def test_postnominal_sides_bind_heads_without_consuming_the_crossbar():
    objects = [dict(id=f'line_{i}',kind='line') for i in range(3)]+triangles()
    text = ('Zwei vertikale Linien und zwei Dreiecke. Dreieck links Spitze nach unten. '
            'Dreieck rechts Spitze nach oben. Linkes Dreieck und linke vertikale Linie zentriert. '
            'Rechtes Dreieck und rechte vertikale Linie zentriert. Eine horizontale Linie.')
    assert orientations(text,objects)==[]
    assert [obj.get('side') for obj in objects[:3]]==[None,None,None]
    assert {obj['side']:obj['tip_direction'] for obj in objects[3:]}=={
        'links':math.pi/2,'rechts':-math.pi/2}
