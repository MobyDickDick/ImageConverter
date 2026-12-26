"""Prepared regression checks, including one real-source fit for manual execution."""
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterDraftSearch import declared_program
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg
from src.iCCModules.imageCompositeConverterSymmetricCircleLines import (
    symmetric_circle_lines_spec, validate_symmetric_circle_lines,
)


DESCRIPTION = (
    'Zuhinterst ist ein Kreis mit einem grauen Rand und einem roten Hintergrund. '
    'Bezüglich der vertikalen Symmetrieachse sind zwei gleich lange weisse Striche gezeichnet. '
    'Zuforderst ist ein grauer Kreisrand, welcher gleich gross und am gleichen Ort wie der '
    'Kreisrand des roten Kreises zuhinterst ist. Die Enden der zwei weissen Linien verschwinden '
    'hinter dem grauen Kreisrand, berühren den grauen Kreisrand aber. '
    'Die Enden der weissen Linien werden am Kreisrand abgeschnitten.'
)


@pytest.mark.parametrize('axis', ['vertikalen', 'horizontalen'])
@pytest.mark.parametrize('fill', ['roten', 'blauen', 'grünen', 'gelben', 'grauen'])
def test_layered_description_compiles_same_two_lines_and_contact(axis, fill):
    description = DESCRIPTION.replace('vertikalen', axis).replace('roten', fill)
    assertions = description_assertions(description)
    assert assertions['objects'] == {'circle': 1, 'line': 2}
    assert not assertions.get('inventory_error')
    assert assertions['symmetric_circle_lines']['touches_rim']
    assert assertions['symmetric_circle_lines']['paint_contract']['fill'] == fill
    assert assertions['description_scene']['uncompiled_relations'] == []
    program = declared_program(description)
    assert program['relation_support'] == 'bounded'
    assert [obj['kind'] for obj in program['objects']] == ['circle', 'line', 'line']


def test_current_catalog_spelling_reaches_the_same_contract():
    root = Path(__file__).resolve().parents[1]
    for folder in ('images_to_convert', 'descriptions'):
        entries = ET.parse(root/'artifacts'/folder/'Finale_Wurzelformen_V3.xml').iter('bild')
        description = next(e.get('beschreibung') for e in entries if e.text == 'AC0201_1.jpg')
        assert symmetric_circle_lines_spec(description) == symmetric_circle_lines_spec(DESCRIPTION)
        assert description_assertions(description)['objects'] == {'circle': 1, 'line': 2}


@pytest.mark.parametrize('extra', [
    ' Zusätzlich ein Quadrat.', ' Ohne Linien.', ' Mit Beschriftung "M".',
    ' Die Linien berühren den Rand nicht.',
])
def test_additional_or_contradictory_claims_do_not_enter_closed_model(extra):
    assert symmetric_circle_lines_spec(DESCRIPTION+extra) is None


@pytest.mark.parametrize('axis', ['vertikalen', 'horizontalen'])
@pytest.mark.parametrize('width,height', [(50, 50), (120, 80)])
def test_arbitrary_proposals_keep_white_chords_on_final_circle(axis, width, height):
    description = DESCRIPTION.replace('vertikalen', axis)
    program = declared_program(description)
    rng = np.random.default_rng(731)
    for _ in range(12):
        values = rng.uniform(.1, .9, (3, STRIDE))
        values[0, :4] = [.5, .5, .6, .6*width/height]
        # Deliberately red line paint and invisible/gradient fill modes must
        # be projected, rather than winning by blending into the red disk.
        values[:, 9:12] = [1., 0., 0.]
        values[:, 15] = 0.
        original = values.copy()
        svg = program_svg(program, values, width, height)
        np.testing.assert_array_equal(values, original)
        validate_symmetric_circle_lines(svg, program['symmetric_circle_lines'])
        validate_svg_assertions(svg, description_assertions(description))
        root = ET.fromstring(svg)
        lines = [n for n in root if n.tag.endswith('line')]
        assert len(lines) == 2
        assert all(n.get('stroke') == '#ebebeb' for n in lines)
        assert all(n.get('clip-path') == 'url(#chord_interior)' for n in lines)
        circle = next(n for n in root if n.tag.endswith('circle'))
        assert circle.get('fill') != 'none'


def ac0203_description(folder='images_to_convert'):
    root = Path(__file__).resolve().parents[1]
    entries = ET.parse(root/'artifacts'/folder/'Finale_Wurzelformen_V3.xml').iter('bild')
    return next(e.get('beschreibung') for e in entries if e.text == 'AC0203_2.jpg')


@pytest.mark.parametrize('axis,angle', [('vertikalen', .0), ('horizontalen', .25)])
def test_perpendicular_start_chords_remain_distinct_after_projection(axis, angle):
    description = DESCRIPTION.replace('vertikalen', axis)
    program = declared_program(description)
    values = np.full((3, STRIDE), .5)
    values[1:, 4] = angle
    svg = program_svg(program, values, 50, 50)
    validate_symmetric_circle_lines(svg, program['symmetric_circle_lines'])


def test_existing_ac0203_editor_svg_is_a_permitted_described_start():
    from src.imageConverterSample import prepare_sample
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory
    root = Path(__file__).resolve().parents[1]
    svg = prepare_sample((root/'artifacts/samples/AC0203_2.svg').read_bytes(), 50, 50)
    assertions = description_assertions(ac0203_description())
    validate_search_inventory(svg, assertions)
    validate_svg_assertions(svg, assertions)


@pytest.mark.parametrize('folder', ['images_to_convert', 'descriptions'])
def test_ac0203_catalog_compiles_green_disk_and_two_white_rim_chords(folder):
    description = ac0203_description(folder)
    spec = symmetric_circle_lines_spec(description)
    assert spec == dict(axis='vertical', light_lines=True, touches_rim=True,
                        paint_contract=dict(fill='grünen', ink='weisse', rim='gray'))
    assertions = description_assertions(description)
    assert assertions['objects'] == {'circle': 1, 'line': 2}
    assert not assertions.get('inventory_error')
    program = declared_program(description)
    assert program['symmetric_circle_lines'] == spec
    assert [obj['kind'] for obj in program['objects']] == ['circle', 'line', 'line']
    values = np.full((3, STRIDE), .5)
    svg = program_svg(program, values, 50, 50)
    validate_svg_assertions(svg, assertions)
    nodes = list(ET.fromstring(svg).iter())
    lines = [node for node in nodes if node.tag.endswith('line')]
    assert len(lines) == 2
    assert all(node.get('stroke') == '#ebebeb' for node in lines)


@pytest.mark.parametrize('extra', [' Zusätzlich ein Quadrat.', ' Ohne Linien.',
                                  ' Die Linien berühren den Rand nicht.'])
def test_ac0203_extra_claims_do_not_enter_closed_circle_model(extra):
    assert symmetric_circle_lines_spec(ac0203_description()+extra) is None


@pytest.mark.parametrize('fault', ['missing_line', 'green_lines', 'red_disk'])
def test_ac0203_rejects_missing_or_invisible_white_lines_and_wrong_fill(fault):
    root = ET.fromstring(valid_svg().replace('#dd2149', '#50a060'))
    circle, first, second = list(root)
    if fault == 'missing_line':
        root.remove(second)
    elif fault == 'green_lines':
        first.set('stroke', '#50a060')
    else:
        circle.set('fill', '#dd2149')
    with pytest.raises(ValueError, match='symmetric_circle_lines:'):
        validate_symmetric_circle_lines(ET.tostring(root, encoding='unicode'),
                                        symmetric_circle_lines_spec(ac0203_description()))


def valid_svg():
    # Independent exact chords of the inner radius 19; mirror axis x=25.
    y = (19**2-10**2)**.5
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50">'
        '<circle cx="25" cy="25" r="20" fill="#dd2149" stroke="#888888" stroke-width="2"/>'
        f'<line x1="15" y1="{25-y}" x2="15" y2="{25+y}" stroke="white"/>'
        f'<line x1="35" y1="{25-y}" x2="35" y2="{25+y}" stroke="white"/>'
        '</svg>'
    )


@pytest.mark.parametrize('background', ['#f9f9f9', '#ecf3f0', '#ffffff'])
@pytest.mark.parametrize('axis', ['vertikalen', 'horizontalen'])
def test_off_center_motif_symmetry_does_not_include_canvas_backing(background, axis):
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations

    root = ET.fromstring(valid_svg())
    group = ET.Element('{http://www.w3.org/2000/svg}g', transform='translate(2 -1)')
    for node in list(root):
        root.remove(node)
        if axis == 'horizontalen' and node.tag.endswith('line'):
            for suffix in ('1', '2'):
                x,y = node.get('x'+suffix), node.get('y'+suffix)
                node.set('x'+suffix, y); node.set('y'+suffix, x)
        group.append(node)
    root.append(ET.Element('{http://www.w3.org/2000/svg}rect',
                          width='50', height='50', fill=background))
    root.append(group)
    assertions = description_assertions(DESCRIPTION.replace('vertikalen', axis))
    svg = ET.tostring(root, encoding='unicode')
    validate_svg_assertions(svg, assertions)
    # Test the general checker independently: a real geometric defect must
    # still fail, even though the unmentioned background is now excluded.
    line = list(group)[1]
    line.set('x1', str(float(line.get('x1'))+1))
    with pytest.raises(ValueError, match='broken_.*_symmetry'):
        validate_scene_relations(ET.tostring(root, encoding='unicode'), assertions['description_scene'])


def test_declared_canvas_sized_rectangle_remains_part_of_scene_symmetry():
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations

    root = ET.fromstring(valid_svg())
    group = ET.Element('{http://www.w3.org/2000/svg}g', transform='translate(2 -1)')
    for node in list(root):
        root.remove(node)
        group.append(node)
    root.append(ET.Element('{http://www.w3.org/2000/svg}rect',
                          width='50', height='50', fill='#f9f9f9'))
    root.append(group)
    scene = description_assertions(DESCRIPTION)['description_scene']
    scene = dict(scene, objects=scene['objects']+[dict(id='rect_0', kind='rect')])
    with pytest.raises(ValueError, match='broken_vertical_symmetry'):
        validate_scene_relations(ET.tostring(root, encoding='unicode'), scene)


@pytest.mark.parametrize('fault', ['red_lines', 'missing_rim', 'zero_rim', 'detached', 'extra_line',
                                  'transparent', 'blue_fill', 'hidden'])
def test_saved_or_template_svg_cannot_discard_declared_structure_and_paint(fault):
    spec = symmetric_circle_lines_spec(DESCRIPTION)
    validate_symmetric_circle_lines(valid_svg(), spec)
    root = ET.fromstring(valid_svg())
    circle, first, second = list(root)
    if fault == 'red_lines':
        first.set('stroke', '#dd2149')
    elif fault == 'missing_rim':
        circle.set('stroke', 'none')
    elif fault == 'zero_rim':
        circle.set('stroke-width', '0')
    elif fault == 'detached':
        first.set('y1', '15')
    elif fault == 'extra_line':
        root.append(ET.fromstring('<line x1="0" y1="0" x2="1" y2="1"/>'))
    elif fault == 'transparent':
        second.set('stroke-opacity', '0')
    elif fault == 'hidden':
        second.set('display', 'none')
    else:
        circle.set('fill', '#2149dd')
    with pytest.raises(ValueError, match='symmetric_circle_lines:'):
        validate_symmetric_circle_lines(ET.tostring(root, encoding='unicode'), spec)


def test_real_source_keeps_visible_white_lines_and_passes_unchanged_edge_gate():
    import cv2
    import fitz
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration
    from src.iCCModules.imageCompositeConverterSymmetricCircleLines import fit_symmetric_circle_lines

    root = Path(__file__).resolve().parents[1]
    image = cv2.imread(str(root/'artifacts/images_to_convert/AC0201_1.jpg'))
    entries = ET.parse(root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
    description = next(e.get('beschreibung') for e in entries if e.text == 'AC0201_1.jpg')

    def render(svg, width, height):
        return render_svg_to_numpy_inprocess(svg, width, height, fitz_module=fitz, np_module=np, cv2_module=cv2)

    with search_configuration(mode='portfolio', seed=42):
        result = fit_symmetric_circle_lines(image.shape[1], image.shape[0], description=description,
            image=image, render_fn=render,
            error_fn=lambda a,b: float(np.mean((a.astype(float)-b)**2)/255**2))
    assert result is not None
    validate_svg_assertions(result['svg'], description_assertions(description))
    assert result['quality']['edge_alignment'] >= .72
    assert result['quality']['normalized_mse'] <= .01
