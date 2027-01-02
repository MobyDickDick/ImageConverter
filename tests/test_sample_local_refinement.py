"""Native fitting must meet image goals without relaxing geometric contracts."""
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree as ET
import time

import numpy as np
from PIL import Image
import pytest

from src.imageConverterSample import prepare_sample, refine, render_svg
from src.imageConverterSampleLocal import fit_local_template, fit_fill_gradients
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterAdaptiveSearch import preferred_quality, vector_candidate_quality
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry


def test_strict_goal_survives_a_lower_weighted_score_without_that_goal():
    from src.imageConverterSample import _sample_result_rank
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_score
    strict = dict(passed=True, normalized_mse=.0004, foreground_mse=.001,
                  foreground_iou=.975, edge_alignment=.91)
    compromise = dict(strict, normalized_mse=.0006, foreground_iou=.999, edge_alignment=.999)
    assert preferred_quality(strict) and not preferred_quality(compromise)
    assert vector_quality_score(compromise) < vector_quality_score(strict)
    assert _sample_result_rank(strict) < _sample_result_rank(compromise)
    assert _sample_result_rank(compromise) < _sample_result_rank(strict, 'broken_relation')


@pytest.mark.parametrize('transform', ['translate(3 4)', 'translate(5 3) rotate(90 20 20) scale(.9)'])
def test_native_local_fit_changes_size_and_paint_with_connected_geometry(transform):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
           f'<g transform="{transform}"><g id="body">'
           '<rect x="10" y="10" width="20" height="20" fill="#dddddd" stroke="#888888" stroke-width="2"/>'
           '<line x1="10" y1="10" x2="30" y2="30" stroke="#888888" stroke-width="2"/>'
           '<line x1="30" y1="10" x2="10" y2="30" stroke="#888888" stroke-width="2"/></g>'
           '<line id="connector" x1="20" y1="30" x2="20" y2="42" stroke="#888888" stroke-width="2"/>'
           '<circle cx="20" cy="45" r="3" fill="#888888"/></g></svg>')
    desired = ET.fromstring(svg)
    desired.find('.//*[@id="body"]').set('transform', 'translate(20 20) scale(.9) translate(-20 -20)')
    desired.find('.//{*}rect').set('fill', '#d5d5d5')
    desired.find('.//*[@id="connector"]').set('y1', '29')
    target = render_svg(ET.tostring(desired, encoding='unicode'), 64, 64)
    topology = TemplateTopology(svg, 64, 64)
    best = dict(loss=float('inf'), svg=svg)

    def consider(candidate):
        if topology.error(candidate):
            return None
        loss = float(np.square(target.astype(float)-render_svg(candidate, 64, 64)).mean())
        if loss < best['loss']:
            best.update(loss=loss, svg=candidate)
        return loss

    initial = consider(svg)
    fit_local_template(svg, 64, 64, consider, deadline=time.monotonic()+30,
                       session=SimpleNamespace(reason=lambda: 'goal' if best['loss'] < .05 else None))
    assert best['loss'] < initial*.05
    assert not topology.error(best['svg'])
    result = ET.fromstring(best['svg'])
    assert len(result.findall('.//{*}rect')) == 1
    assert len(result.findall('.//{*}line')) == 3
    assert len(result.findall('.//{*}circle')) == 1
    assert result.find('.//*[@id="connector"]').get('y2') == '42'


@pytest.mark.parametrize('transform', ['', 'translate(40 0) rotate(90)'])
def test_visible_fill_regression_recovers_native_gradient_in_transformed_coordinates(transform):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48">'
           f'<g transform="{transform}"><rect x="5" y="6" width="28" height="26" fill="#aaaaaa"/></g></svg>')
    target_root = ET.fromstring(svg)
    definitions = ET.SubElement(target_root, '{http://www.w3.org/2000/svg}defs')
    gradient = ET.SubElement(definitions, '{http://www.w3.org/2000/svg}linearGradient',
                            id='paint', x1='0', x2='1', y1='0', y2='0')
    # Object-bounding-box values are fractions; this target is independent of
    # the fitter's display-space/userSpaceOnUse gradient construction.
    ET.SubElement(gradient, '{http://www.w3.org/2000/svg}stop', offset='0', **{'stop-color':'#999999'})
    ET.SubElement(gradient, '{http://www.w3.org/2000/svg}stop', offset='1', **{'stop-color':'#dddddd'})
    target_root.find('.//{*}rect').set('fill', 'url(#paint)')
    target = render_svg(ET.tostring(target_root, encoding='unicode'), 48, 48)
    best = dict(loss=float('inf'), svg=svg)

    def consider(candidate):
        loss = float(np.square(target.astype(float)-render_svg(candidate, 48, 48)).mean()/255**2)
        if loss < best['loss']:
            best.update(loss=loss, svg=candidate)
        return loss

    initial = consider(svg)
    fit_fill_gradients(svg, target, render_svg, consider, deadline=time.monotonic()+15,
                       session=SimpleNamespace(reason=lambda: None))
    assert best['loss'] < min(.0001, initial*.1)
    root = ET.fromstring(best['svg'])
    assert len(root.findall('.//{*}linearGradient')) == 1
    assert len(root.findall('.//{*}stop')) == 2
    assert not root.findall('.//{*}image')
    assert root.find('.//{*}rect').get('width') == '28'


def test_ac0221_reaches_strict_goal_and_preserves_export_contract(tmp_path):
    root = Path(__file__).resolve().parents[1]
    fixtures = Path(__file__).parent/'fixtures/sample_local'
    sample = fixtures/'AC0221_M_sia.svg'
    source = root/'artifacts/images_to_convert/AC0221_M_sia.jpg'
    description = (fixtures/'description.txt').read_text(encoding='utf-8')
    original = sample.read_bytes()
    target = np.asarray(Image.open(source).convert('RGB'))
    height, width = target.shape[:2]
    prepared = prepare_sample(original, width, height)
    assert not preferred_quality(vector_candidate_quality(target, render_svg(prepared, width, height), prepared))
    output = tmp_path/'result.svg'
    report = refine(source, sample, output, description, 180, seed=1)
    assert report['passed'] and report['search_goal_reached'], report
    assert preferred_quality(report['final_quality'])
    result = output.read_text(encoding='utf-8')
    assertions = description_assertions(description)
    validate_svg_assertions(result, assertions)
    validate_known_geometry(result, assertions)
    assert not TemplateTopology(prepared, width, height).error(result)
    from tools.evaluate_svg_text_baseline import render_librsvg
    independent = render_librsvg(result, width, height)[:, :, ::-1].copy()
    assert preferred_quality(vector_candidate_quality(target, independent, result))
    assert sample.read_bytes() == original
