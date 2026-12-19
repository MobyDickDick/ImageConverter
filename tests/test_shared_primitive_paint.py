"""Prepared invariants across primitive families; no renderer or conversion worker."""
from copy import deepcopy
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry, validate_scene_relations
from src.iCCModules.imageCompositeConverterScopedPaint import scoped_paint_claims, validate_scoped_paint, constrain_parameters
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg, geometry, relation_error
from src.imageConverterDraftSearch import declared_program
from src.imageConverterParameterSpace import active_fields

FORMS = [
    ('Ein Kreis', 'circle', '<circle cx="40" cy="40" r="20" {paint}/>'),
    ('Eine Ellipse', 'ellipse', '<ellipse cx="40" cy="40" rx="25" ry="15" {paint}/>'),
    ('Ein Rechteck', 'rect', '<rect x="15" y="25" width="50" height="30" {paint}/>'),
    ('Ein Quadrat', 'square', '<path d="M20 20 H60 V60 H20 Z" {paint}/>'),
    ('Eine Raute', 'rhombus', '<polygon points="40,10 60,40 40,70 20,40" {paint}/>'),
    ('Ein Dreieck', 'triangle', '<path d="M40 10 L15 60 L65 60 Z" {paint}/>'),
]


def svg(body):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'+body+'</svg>'


@pytest.mark.parametrize('subject,kind,form', FORMS)
@pytest.mark.parametrize('wording', ['ohne Füllung', 'ohne Hintergrund', 'ist ungefüllt'])
def test_closed_families_enforce_local_outline(subject, kind, form, wording):
    claims, _ = scoped_paint_claims((subject+' '+wording+'.').casefold())
    validate_scoped_paint(svg(form.format(paint='fill="none" stroke="white" stroke-width="2"')), claims)
    for paint in ['fill="red" stroke="white"', 'fill="none" stroke="none"',
                  'fill="none" stroke="white" stroke-opacity="0"']:
        with pytest.raises(ValueError):
            validate_scoped_paint(svg(form.format(paint=paint)), claims)
    assert any(c['kind']==kind and c['fill']=='outline' for c in claims)


@pytest.mark.parametrize('subject,kind,form', FORMS)
def test_filled_families_reject_empty_and_hidden_paint(subject, kind, form):
    claims, _ = scoped_paint_claims((subject+' ist gefüllt.').casefold())
    validate_scoped_paint(svg(form.format(paint='fill="red"')), claims)
    for paint in ['fill="none" stroke="red"', 'fill="red" fill-opacity="0"',
                  'fill="red" visibility="hidden"']:
        with pytest.raises(ValueError):
            validate_scoped_paint(svg(form.format(paint=paint)), claims)
    with pytest.raises(ValueError):
        validate_scoped_paint(svg('<g opacity="0">'+form.format(paint='fill="red"')+'</g>'), claims)


@pytest.mark.parametrize('subject,kind,form', FORMS)
def test_outline_projection_does_not_disable_other_objects(subject, kind, form):
    claims, _ = scoped_paint_claims((subject+' ohne Hintergrund.').casefold())
    program = dict(objects=[dict(id='target',kind=kind),dict(id='other',kind='line')],
                   relations=[],paint_claims=claims,outline=True,no_gradient=False)
    values = np.full((2,STRIDE),.5)
    projected = constrain_parameters(program,values).reshape(2,STRIDE)
    assert projected[0,15]==0 and np.array_equal(projected[1],values[1])
    fields = active_fields(program,False)
    assert 6 not in fields[0] and 5 in fields[1] and 9 in fields[1]


def test_different_fills_of_same_family_match_injectively_without_svg_ids():
    claims,_=scoped_paint_claims('ein ungefüllter kreis und ein gefüllter kreis.')
    outline='<circle cx="25" cy="40" r="15" fill="none" stroke="gray"/>'
    filled='<circle cx="75" cy="40" r="15" fill="red"/>'
    validate_scoped_paint(svg(filled+outline),claims)
    with pytest.raises(ValueError):
        validate_scoped_paint(svg(outline+outline.replace('25','75')),claims)


def test_paint_and_position_share_one_consistent_assignment():
    assertions=description_assertions('Ein ungefüllter Kreis und ein gefüllter Kreis.')
    scene=deepcopy(assertions['description_scene'])
    scene['objects'][0]['side']='links'
    scene['objects'][1]['side']='rechts'
    outline='<circle cx="25" cy="40" r="15" fill="none" stroke="gray"/>'
    filled='<circle cx="75" cy="40" r="15" fill="red"/>'
    validate_scene_relations(svg(filled+outline),scene)
    with pytest.raises(ValueError):
        validate_scene_relations(svg(outline.replace('25','75')+filled.replace('75','25')),scene)


def test_known_paint_cannot_be_bypassed_by_partial_geometry_validation():
    assertions=description_assertions('Ein Kreis ohne Füllung.')
    with pytest.raises(ValueError):
        validate_known_geometry(svg('<circle cx="40" cy="40" r="20" fill="red"/>'),assertions)


def test_unbound_reference_and_conflicting_fill_remain_explicit():
    assertions=description_assertions('Zwei Kreise. Der Kreis ist ungefüllt.')
    assert any(i['code']=='unresolved_paint_scope' for i in assertions['description_scene']['issues'])
    with pytest.raises(ValueError):
        validate_svg_assertions(svg('<circle cx="25" cy="40" r="15" fill="none" stroke="gray"/>'
                                    '<circle cx="75" cy="40" r="15" fill="none" stroke="gray"/>'),assertions)
    conflict=description_assertions('Ein gefüllter Kreis. Der Kreis ist ungefüllt.')
    assert 'conflicting' in conflict['inventory_error']


def test_negation_quotes_and_other_subjects_do_not_leak_fill():
    claims,_=scoped_paint_claims('ein kreis ist nicht gefüllt. ein rechteck ist nicht ungefüllt. '
                               'beschriftung "ein ungefülltes dreieck".')
    assert [(c['kind'],c['fill']) for c in claims]==[('circle','outline'),('rect','filled')]
    claims,_=scoped_paint_claims('ein kreis und ein rechteck ohne hintergrund.')
    assert [c['kind'] for c in claims]==['rect']


@pytest.mark.parametrize('encoding', ['rect','polygon','path'])
def test_rectangle_border_rule_uses_shared_geometry_for_all_encodings(encoding):
    claims,_=scoped_paint_claims('zwei rechtecke. beide rechtecke haben gleich breite ränder.')
    shape=dict(rect='<rect x="10" y="20" width="30" height="20" {paint}/>',
               polygon='<polygon points="10,20 40,20 40,40 10,40" {paint}/>',
               path='<path d="M10 20 H40 V40 H10 Z" {paint}/>')[encoding]
    first=shape.format(paint='fill="none" stroke="gray" stroke-width="2"')
    second=shape.format(paint='fill="none" stroke="gray" stroke-width="2" transform="translate(45 0)"')
    validate_scoped_paint(svg(first+second),claims)
    with pytest.raises(ValueError):
        validate_scoped_paint(svg(first+second.replace('stroke-width="2"','stroke-width="3"')),claims)


DESCRIPTION=('Kreis mit grauem Rand und roter Füllung. Im Kreis eingeschrieben ist ein Dreieck '
             'mit weissem Rand ohne Füllung mit einer Ecke nach oben. '
             'Alle Ecken des Dreiecks berühren den Kreisrand. Die untere Seite ist waagerecht. '
             'Die Form ist symmetrisch bezüglich einer vertikalen Symmetrieachse.')


def test_inscribed_proposals_obey_contact_direction_and_paint_without_rendering():
    program=declared_program(DESCRIPTION)
    assert program is not None
    assert 'contact' not in program['description_scene']['uncompiled_relations']
    for turn in range(8):
        values=np.random.default_rng(turn).uniform(.15,.8,(2,STRIDE))
        candidate=program_svg(program,values,100,100)
        validate_svg_assertions(candidate,description_assertions(DESCRIPTION))
        assert relation_error(program,geometry(program,values,100,100),100,100)<1e-12
        root=ET.fromstring(candidate)
        triangle=root.find('{*}polygon')
        points=np.array([[float(x) for x in p.split(',')] for p in triangle.get('points').split()])
        assert points[0,1]<points[1:,1].min()
        assert np.isclose(points[1,1],points[2,1])
        assert triangle.get('fill')=='none' and triangle.get('stroke')=='#ffffff'


def test_circle_rim_width_and_rgb_stay_free_with_an_outlined_triangle():
    program=declared_program(DESCRIPTION)
    fields=active_fields(program,False)
    ci=next(i for i,o in enumerate(program['objects']) if o['kind']=='circle')
    ti=next(i for i,o in enumerate(program['objects']) if o['kind']=='triangle')
    assert {5,9}.issubset(fields[ci])
    assert not {10,11}.intersection(fields[ci])  # One free brightness for the prescribed gray rim.
    assert 4 not in fields[ti] and 9 not in fields[ti]
    base=np.full((2,STRIDE),.5)
    first=ET.fromstring(program_svg(program,base,100,100)).find('{*}circle')
    base[ci,5]=.8
    base[ci,9:12]=[.2,.3,.4]
    second=ET.fromstring(program_svg(program,base,100,100)).find('{*}circle')
    assert first.get('stroke')!=second.get('stroke')
    assert first.get('stroke-width')!=second.get('stroke-width')


def test_one_known_contact_does_not_hide_an_unrelated_contact():
    assertions=description_assertions(DESCRIPTION+' Zwei Linien berühren etwas.')
    assert 'contact' in assertions['description_scene']['uncompiled_relations']


@pytest.mark.parametrize('direction,axis,sign', [('oben',1,-1),('unten',1,1),('links',0,-1),('rechts',0,1)])
def test_inscription_preserves_all_cardinal_tip_directions(direction,axis,sign):
    text=('Ein Kreis. Im Kreis eingeschrieben ist ein Dreieck ohne Füllung '
          f'mit Spitze nach {direction}.')
    program=declared_program(text)
    assert program is not None
    values=np.full((2,STRIDE),.4)
    candidate=program_svg(program,values,100,100)
    validate_svg_assertions(candidate,description_assertions(text))
    shapes=geometry(program,values,100,100)
    points=shapes['triangle_0']['points']
    assert sign*(points[0,axis]-points[1:,axis].mean())>0


def test_transparent_group_cannot_hide_a_required_white_border():
    claims,_=scoped_paint_claims('ein kreis mit weissem rand.')
    circle='<circle cx="40" cy="40" r="20" fill="red" stroke="white"/>'
    validate_scoped_paint(svg(circle),claims)
    with pytest.raises(ValueError):
        validate_scoped_paint(svg('<g opacity="0">'+circle+'</g>'),claims)


def test_canvas_sized_colored_square_is_not_discarded_when_explicitly_declared():
    claims,_=scoped_paint_claims('ein gefülltes quadrat.')
    validate_scoped_paint(svg('<rect width="100" height="100" fill="red"/>'),claims)



def test_quoted_direction_does_not_become_a_geometric_obligation():
    assertions=description_assertions('Ein Dreieck. Beschriftung "Spitze nach unten".')
    assert not any('tip_direction' in o for o in assertions['description_scene']['objects'])


def test_opposite_tip_directions_are_reported_as_a_conflict():
    assertions=description_assertions('Ein Dreieck mit Spitze nach oben. Das Dreieck mit Spitze nach unten.')
    assert 'conflicting' in assertions['inventory_error']
@pytest.mark.parametrize('summary', ['Quadrat oben. ', 'Kelle mit Quadrat oben und Griff nach unten. '])
def test_unquantified_summary_does_not_shift_the_explicit_paint_ordinal(summary):
    from src.iCCModules.imageCompositeConverterPrimitivePaint import primitive_paint_claims,validate_primitive_paint
    claims = primitive_paint_claims(summary+'Ein gefülltes Quadrat mit Kontur.')
    assert claims == [dict(kind='square',claim='primitive_paint',indices=[0],fill='filled')]
    svg = '<svg width="30" height="30"><rect x="5" y="5" width="20" height="20" fill="#aaaaaa" stroke="#222222"/></svg>'
    validate_primitive_paint(svg,claims)
    with pytest.raises(ValueError,match='scoped_paint:primitive_obligation'):
        validate_primitive_paint(svg.replace('fill="#aaaaaa"','fill="none"'),claims)


def test_two_unquantified_rectangles_keep_distinct_paint_obligations():
    from src.iCCModules.imageCompositeConverterPrimitivePaint import primitive_paint_claims,validate_primitive_paint
    text = ('Hochkantiges Rechteck mit grauer Kontur. Rechts steht ein schmales, hohes, '
            'ungefülltes Rechteck mit grauer Kontur.')
    claims = primitive_paint_claims(text)
    assert [c['indices'] for c in claims] == [[0],[1]]
    assert [c['fill'] for c in claims] == ['unspecified','outline']
    svg = ('<svg width="70" height="90"><rect x="5" y="5" width="50" height="75" fill="#aaaaaa" stroke="#777777"/>'
           '<rect x="35" y="15" width="10" height="45" fill="none" stroke="#777777"/></svg>')
    validate_primitive_paint(svg,claims)
    for changed in (svg.replace('fill="none"','fill="#aaaaaa"'),svg.replace('fill="#aaaaaa" stroke="#777777"','fill="#aaaaaa" stroke="#ff0000"')):
        with pytest.raises(ValueError,match='scoped_paint:primitive_obligation'):
            validate_primitive_paint(changed,claims)
