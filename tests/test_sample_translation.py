"""Local placement corrections retain native parts and their contact gates."""
from pathlib import Path
import time
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src.imageConverterSample import prepare_sample, render_svg, refine
from src.imageConverterSampleTranslation import fit_translations
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality, vector_quality_score


@pytest.mark.parametrize('transform', ['translate(3 4)', 'translate(3 4) rotate(90 20 20) scale(.8)'])
@pytest.mark.parametrize('connector', ['line', 'path'])
def test_local_translation_moves_crossed_panel_together_in_display_pixels(transform, connector):
    from src.iCCModules.imageCompositeConverterArrowAssertions import _transform
    from src.iCCModules.imageCompositeConverterRepresentation import path_points
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
           f'<g transform="{transform}"><rect id="panel" x="10" y="10" width="20" height="20" '
           'fill="#ddd" stroke="#888" stroke-width="2"/>'
           '<line id="a" x1="10" y1="10" x2="30" y2="30" stroke="#888" stroke-width="2"/>'
           '<line id="b" x1="30" y1="10" x2="10" y2="30" stroke="#888" stroke-width="2"/></g>'
           '<circle id="fixed" cx="54" cy="54" r="4" fill="#888"/></svg>')
    root = ET.fromstring(svg)
    a, b, c, d, tx, ty = _transform(transform)
    matrix = np.array([[a, c], [b, d]])
    endpoints = np.array([[20., 30.], [20., 39.]])@matrix.T+[tx, ty]
    connection = ET.SubElement(root, '{http://www.w3.org/2000/svg}'+connector,
                               id='connector', stroke='#888', **{'stroke-width': '2'})
    if connector == 'line':
        connection.attrib.update(dict(zip(('x1', 'y1', 'x2', 'y2'), map(str, endpoints.ravel()))))
    else:
        connection.set('d', 'M %g %g L %g %g' % tuple(endpoints.ravel()))
    svg = ET.tostring(root, encoding='unicode')
    target_root = ET.fromstring(svg)
    group = target_root.find('{*}g')
    displacement = -.5*matrix[:, 1]/np.linalg.norm(matrix[:, 1])
    group.set('transform', f'translate({displacement[0]} {displacement[1]}) '+group.get('transform'))
    attached = target_root.find('.//*[@id="connector"]')
    desired = endpoints.copy(); desired[0] += displacement
    if connector == 'line':
        attached.attrib.update(dict(zip(('x1', 'y1', 'x2', 'y2'), map(str, desired.ravel()))))
    else:
        attached.set('d', 'M %g %g L %g %g' % tuple(desired.ravel()))
    target = render_svg(ET.tostring(target_root, encoding='unicode'), 64, 64)
    topology = TemplateTopology(svg, 64, 64)
    best = {'loss': float('inf'), 'svg': svg}

    def consider(candidate):
        if topology.error(candidate):
            return 1000.
        loss = float(np.square(target.astype(float)-render_svg(candidate, 64, 64)).mean())
        if loss < best['loss']:
            best.update(loss=loss, svg=candidate)
        return loss

    initial = consider(svg)
    fit_translations(svg, 64, 64, consider, deadline=time.monotonic()+10,
                     session=SimpleNamespace(reason=lambda: None))
    assert best['loss'] < initial*.05
    assert not topology.error(best['svg'])
    output = ET.fromstring(best['svg'])
    assert output.find('.//{*}circle').attrib == ET.fromstring(svg).find('.//{*}circle').attrib
    connected = output.find('.//*[@id="connector"]')
    actual = (np.array([float(connected.get(k)) for k in ('x1','y1','x2','y2')]).reshape(2,2)
              if connector == 'line' else np.asarray(path_points(connected)[0][0]))
    assert np.allclose(actual, desired, atol=.01)
    for identifier in ('panel', 'a', 'b'):
        before = ET.fromstring(svg).find(f'.//*[@id="{identifier}"]')
        after = output.find(f'.//*[@id="{identifier}"]')
        assert {k:v for k,v in after.attrib.items() if k != 'transform'} == before.attrib


def test_ac0221_passing_alignment_still_receives_local_placement_correction(tmp_path, monkeypatch):
    # Exercise the real raster/template, without spending the local budget on
    # unrelated replacement models or repeating the tested global pose search.
    from src.iCCModules import imageCompositeConverterSampleAlignment as alignment
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    root = Path(__file__).resolve().parents[1]
    source = root/'artifacts/images_to_convert/AC0221_M_sia.jpg'
    sample = root/'artifacts/samples/AC0221_M_sia.svg'
    original = sample.read_bytes()
    prepared = prepare_sample(original, 30, 45)
    target = np.asarray(Image.open(source).convert('RGB'))
    initial = vector_candidate_quality(target, render_svg(prepared, 30, 45), prepared)
    assert initial['passed']

    def aligned(root, target, render_fn, *, initial, **kwargs):
        svg = ET.tostring(root, encoding='unicode')
        return dict(svg=svg, rendered=initial, error=0., evaluations=0, accepted=0,
                    transform={'scale_x': 1., 'scale_y': 1.})

    monkeypatch.setattr(alignment, 'align_sample', aligned)
    monkeypatch.setattr(runtime, 'scene_reconstruction_fitters', lambda: [])
    output = tmp_path/'result.svg'
    description = ('Oben: Ein Quadrat mit grauem Rand und grau gezeichneten Diagonalen. '
                   'Unten am Quadrat ist eine vertikale Linie und ganz zuunterst ein kleiner grauer Kreis. '
                   'Unten: Drei gleichschenklige Dreiecke, deren gleichlange Seiten zum kleinen Kreis zulaufen.')
    report = refine(source, sample, output, description, 15, seed=1)
    assert report['passed'], report
    assert vector_quality_score(report['final_quality']) < vector_quality_score(initial)*.95
    assert report['final_mse'] < initial['normalized_mse']
    assert not TemplateTopology(prepared, 30, 45).error(output.read_text(encoding='utf-8'))
    assert sample.read_bytes() == original
