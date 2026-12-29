from pathlib import Path
from xml.etree import ElementTree as ET
import cv2
import numpy as np
import pytest
from src.iCCModules.imageCompositeConverterMotorValve import fit_motor_valve
from tools.evaluate_motor_valve_recheck import symbol_semantics
from tools.review_conversion_quality import normalized_mse
from tools.run_plan_b_variations import render, measure_quality

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'artifacts/evaluation/motor_valve_recheck_v1'
DESCRIPTION=(FOLDER/'description.txt').read_text(encoding='utf-8')


def fit(image,description=DESCRIPTION,render_fn=render):
    return fit_motor_valve(image.shape[1],image.shape[0],description=description,image=image,
        render_fn=render_fn,error_fn=lambda a,b:normalized_mse(a,b)[0])


@pytest.mark.parametrize('size',['L','M','S'])
def test_observed_catalog_sizes_pass_strict_gates_without_name_or_reference(size):
    image=cv2.imread(str(ROOT/f'artifacts/images_to_convert/AC0232_{size}.jpg'))
    result=fit(image)
    assert result is not None
    assert result['error'] < result['initial_error']
    assert measure_quality(image,result['svg'])['satisfactory']
    assert symbol_semantics(result['svg'])==1


@pytest.mark.parametrize('label',['R','P'])
@pytest.mark.parametrize('scale',[.8,1.4])
def test_independent_scene_with_other_glyph_palette_scale_and_position(label,scale):
    svg=(FOLDER/'independent.svg').read_text(encoding='utf-8').replace('>R</text>',f'>{label}</text>')
    image=render(svg,round(120*scale),round(86*scale))
    result=fit(image,DESCRIPTION.replace('"M"',f'"{label}"'))
    assert result is not None
    assert measure_quality(image,result['svg'])['satisfactory']
    assert symbol_semantics(result['svg'],label)==1


@pytest.mark.parametrize('kind',['wing','glyph','connector','extra','wrong_letter'])
def test_incomplete_or_contradictory_scenes_are_rejected(kind):
    root=ET.fromstring((FOLDER/'independent.svg').read_text(encoding='utf-8'))
    if kind=='wing':
        root.remove(root.findall('{*}path')[-1])
    elif kind=='glyph':
        root.remove(root.find('{*}text'))
    elif kind=='connector':
        root.remove(root.find('{*}line'))
    elif kind=='extra':
        ET.SubElement(root,'circle',cx='110',cy='74',r='6',fill='#333333')
    image=render(ET.tostring(root,encoding='unicode'),120,86)
    description=DESCRIPTION.replace('"M"','"P"' if kind=='wrong_letter' else '"R"')
    assert fit(image,description) is None


def test_failed_renderer_and_wrong_topology_description_are_rejected():
    image=render((FOLDER/'independent.svg').read_text(encoding='utf-8'),120,86)
    assert fit(image,render_fn=lambda *args:None) is None
    description=DESCRIPTION.replace('"M"','"R"')
    assert fit(image,description.replace('Griff nach rechts','Griff nach links')) is None


def test_head_direction_word_order_and_horizontal_synonym_preserve_fit():
    svg=(FOLDER/'independent.svg').read_text(encoding='utf-8')
    image=render(svg,120,86)
    description=DESCRIPTION.replace('"M"','"R"').replace('links, oben und unten','oben, unten sowie links').replace('waagerechter','horizontaler')
    result=fit(image,description)
    assert result is not None and measure_quality(image,result['svg'])['satisfactory']


def test_independent_topology_checker_rejects_missing_wing_and_wrong_letter():
    svg=(FOLDER/'independent.svg').read_text(encoding='utf-8')
    assert symbol_semantics(svg,'R')==1
    root=ET.fromstring(svg)
    root.remove(root.findall('{*}path')[0])
    assert symbol_semantics(ET.tostring(root,encoding='unicode'),'R')==0
    assert symbol_semantics(svg.replace('>R</text>','>M</text>'),'R')==0


def test_independent_motor_decoder_accepts_only_an_exact_intrinsic_viewport_clip():
    source = (FOLDER/'independent.svg').read_text(encoding='utf-8')
    for fault in (None, 'smaller', 'transformed', 'object_space', 'viewbox'):
        root = ET.fromstring(source)
        root.set('clip-path', 'url(#viewport)')
        ns = '{http://www.w3.org/2000/svg}'
        clip = ET.SubElement(ET.SubElement(root, ns+'defs'), ns+'clipPath', id='viewport')
        rect = ET.SubElement(clip, ns+'rect', x='0', y='0', width=root.get('width'), height=root.get('height'))
        if fault == 'smaller':
            rect.set('height', '1')
        elif fault == 'transformed':
            rect.set('transform', 'translate(0 10)')
        elif fault == 'object_space':
            clip.set('clipPathUnits', 'objectBoundingBox')
        elif fault == 'viewbox':
            root.set('viewBox', '0 0 1 1')
        assert symbol_semantics(ET.tostring(root, encoding='unicode'), 'R') == float(fault is None), fault


def test_bounded_motor_control_preserves_horizontal_axis_and_full_description(request):
    import json
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, tracked_renderer
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    prior = ROOT/'artifacts/evaluation/scheduler_search_v1'
    case = json.loads((prior/'report.json').read_text(encoding='utf-8'))['cases'][1]
    image = cv2.imread(str(prior/case['image']))
    session = ImageSearch(SearchPolicy(seconds=15, max_seconds=15, minimum_seconds=15), seed=17, render_budget=256)
    session.bind_reference(image)
    with image_search(session):
        result = fit(image, case['description'], tracked_renderer(render))
    assert result is not None, session.report()
    validate_svg_assertions(result['svg'], description_assertions(case['description']))
    assert measure_quality(image, result['svg'])['satisfactory']
    assert symbol_semantics(result['svg']) == 1.
    assert session.renderings <= 256
    anchor, improvements = float('inf'), 0
    for attempt in session.attempts:
        if (attempt.get('event') != 'candidate_measured'
                or attempt.get('scope') != 'intermediate'
                or attempt.get('objective') != 'raster_motor_valve_v1'):
            continue
        error = attempt['error']
        if not np.isfinite(anchor):
            anchor = error
        elif anchor-error >= max(1e-9,abs(anchor)*session.policy.relative_gain):
            anchor = error
            improvements += 1
    assert improvements > 0
    request.node.user_properties.extend([
        ('meaningful_improvements', improvements), ('relative_gain', session.policy.relative_gain),
        ('renderings', session.renderings), ('render_budget', session.render_budget),
        ('initial_error', result['initial_error']), ('final_error', result['error']),
    ])
