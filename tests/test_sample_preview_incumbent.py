"""Keep the supplied solution visible throughout real GUI worker phases."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src import imageConverterGui as gui
from src.imageConverterPreview import PreviewPublisher, AttemptJournal
from src.imageConverterSample import prepare_sample, render_svg

ROOT = Path(__file__).resolve().parents[1]


def reported_case():
    name = 'AC0120_M.jpg'
    description = next(node.get('beschreibung') for node in ET.parse(
        ROOT/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild') if node.text == name)
    return ROOT/'artifacts/images_to_convert'/name, ROOT/'artifacts/samples/AC0120_M.svg', description


def test_reported_editor_template_satisfies_its_inventory(tmp_path):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterRepresentation import logical_inventory
    source, sample, description = reported_case()
    with Image.open(source) as image:
        w, h = image.size
    svg = prepare_sample(sample.read_bytes(), w, h)
    assertions = description_assertions(description)
    measured = logical_inventory(svg, assertions['objects'], assertions.get('symbol_strokes', 0))
    (tmp_path/'inventory.json').write_text(json.dumps(dict(assertions=assertions, actual=measured), indent=2))
    validate_svg_assertions(svg, assertions)


def test_preview_does_not_trade_away_the_supplied_pixel_baseline(tmp_path, monkeypatch):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32">'
           '<circle cx="16" cy="16" r="10" fill="#999"/></svg>')
    target = render_svg(svg, 32, 32)
    source, output = tmp_path/'source.png', tmp_path/'live-preview.svg'
    Image.fromarray(target).save(source)
    (tmp_path/'sample.svg').write_text(svg)
    baseline = dict(passed=False, normalized_mse=.00755, foreground_mse=.0166,
                    foreground_iou=.7678, edge_alignment=.7086)
    tradeoff = dict(baseline, normalized_mse=.01305, foreground_mse=.0292,
                   foreground_iou=.7297, edge_alignment=.7700)
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    monkeypatch.setattr(adaptive, 'vector_candidate_quality',
                        lambda reference, pixels, candidate: baseline if '#999' in candidate else tradeoff)
    monkeypatch.setenv('ICC_GUI_USE_STARTS', '1')
    publisher = PreviewPublisher(source, output, description='Ein Kreis.')
    try:
        publisher.consider(svg, target, bgr=False)
        worse = svg.replace('#999', '#777')
        publisher.consider(worse, render_svg(worse, 32, 32), bgr=False)
        assert '#999' in output.read_text()
        assert '#999' in (tmp_path/'manual-preview.svg').read_text()
        assert AttemptJournal(tmp_path).count == 2
    finally:
        publisher.close()


def test_native_cross_outline_counts_two_diagonals_without_authorizing_other_paths():
    from src.iCCModules.imageCompositeConverterRepresentation import logical_inventory, path_points
    outline = '0,0 2,0 5,3 8,0 10,0 10,2 7,5 10,8 10,10 8,10 5,7 2,10 0,10 0,8 3,5 0,2'
    svg = f'<svg width="10" height="10"><polygon points="{outline}"/></svg>'
    assert logical_inventory(svg, {'diagonal': 2}) == {'diagonal': 2}
    bent = svg.replace('5,3', '5,4')
    assert logical_inventory(bent, {'diagonal': 2}) != {'diagonal': 2}
    missing = svg.replace('8,0 10,0 10,2', '6,2')
    assert logical_inventory(missing, {'diagonal': 2}) != {'diagonal': 2}
    extra = svg.replace('</svg>', '<circle cx="5" cy="5" r="1"/></svg>')
    assert logical_inventory(extra, {'diagonal': 2}) == {'diagonal': 2, 'circle': 1}
    for data in ('M0 0 C3 0 7 0 10 0', 'M0 0 c3 0 7 0 10 0'):
        assert path_points(ET.fromstring(f'<path d="{data}"/>'))
    for data in ('M0 0 C3 1 7 0 10 0', 'M0 0 C-3 0 7 0 10 0', 'M0 0 C7 0 3 0 10 0'):
        assert not path_points(ET.fromstring(f'<path d="{data}"/>'))


@pytest.mark.parametrize('profile', ['quick', 'explore5'])
@pytest.mark.per_test_timeout(60, fail_on_timeout=True)
def test_reported_original_keeps_the_template_in_worker_and_export(tmp_path, monkeypatch, profile):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    from tools.evaluate_svg_text_baseline import render_librsvg
    source, sample, description = reported_case()
    original = sample.read_bytes()
    monkeypatch.setitem(gui.PROFILES, profile, (3, 10))
    manager = gui.Jobs(tmp_path/'jobs')
    manager.project_directory = tmp_path/'project'
    try:
        job = manager.upload(source.name, source.read_bytes())
        manager.attach_sample(job['id'], sample.name, original)
        started = manager.start(job['id'], description, profile, seed=17)
        manager.threads[-1].join(40)
        result = manager.snapshot(started['id'])
        folder = manager.folder(started['id'])
        (tmp_path/'result-report.json').write_text(json.dumps(result, indent=2))
        assert result['status'] == 'done' and result['result'], result
        with Image.open(folder/'source.png') as image:
            target = np.asarray(image.convert('RGB'))[:, :, ::-1].copy()
        h, w = target.shape[:2]
        baseline = render_librsvg(prepare_sample(original, w, h), w, h)
        paths = [folder/'result.svg', manager.preview_file(started['id']), manager.export_file(started['id'])]
        qualities = {}
        for path in paths:
            assert path and path.is_file(), str(path)
            pixels = render_librsvg(path.read_text(encoding='utf-8'), w, h)
            qualities[path.name] = pixel_quality(target, pixels)
            assert qualities[path.name]['normalized_mse'] <= pixel_quality(target, baseline)['normalized_mse'] + .0001
        (tmp_path/'independent.json').write_text(json.dumps(qualities, indent=2))
        pixels = render_librsvg((folder/'result.svg').read_text(encoding='utf-8'), w, h)
        Image.fromarray(np.concatenate([target, baseline, pixels], axis=1)[:, :, ::-1]).resize(
            (w*18, h*6)).save(tmp_path/'original-template-result.png')
        assert sample.read_bytes() == original
    finally:
        manager.close()
