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
