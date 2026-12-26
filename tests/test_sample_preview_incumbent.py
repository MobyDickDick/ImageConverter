"""Keep the supplied solution visible throughout real GUI worker phases."""
import json
import time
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
    assert assertions.get('symbol_strokes') == 3, assertions
    assert measured == assertions['objects'], measured
    validate_svg_assertions(svg, assertions)


@pytest.mark.parametrize('symbols', [
    'ein Pluszeichen oberhalb eines Minuszeichens',
    'ein Minuszeichen unterhalb eines Pluszeichens',
    'ein Pluszeichen und ein Minuszeichen',
])
def test_genitive_symbol_names_keep_all_three_owned_bars(symbols):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    assert description_assertions('Ein Rechteck mit '+symbols+'.')['symbol_strokes'] == 3
    assert not description_assertions('Ein Rechteck ohne Pluszeichen und ohne Minuszeichen.').get('symbol_strokes')


@pytest.mark.parametrize('reuse', [True, False])
@pytest.mark.parametrize('backend', ['primary', 'standards'])
@pytest.mark.parametrize('unmet_relation', [False, True])
def test_preview_does_not_trade_away_the_supplied_pixel_baseline(tmp_path, monkeypatch, reuse, backend, unmet_relation):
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
    improved = dict(baseline, normalized_mse=.006, foreground_mse=.014,
                    foreground_iou=.80, edge_alignment=.75)
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    monkeypatch.setattr(adaptive, 'vector_candidate_quality',
                        lambda reference, pixels, candidate: baseline if '#999' in candidate else
                        tradeoff if backend == 'primary' else improved)
    from src import imageConverterPreview as preview_module
    monkeypatch.setattr(preview_module, 'standards_quality',
                        lambda reference, candidate: baseline if '#999' in candidate else tradeoff)
    monkeypatch.setenv('ICC_GUI_USE_STARTS', str(int(reuse)))
    if unmet_relation:
        from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
        original_validate = language.validate_svg_assertions
        def validate(candidate, assertions):
            if '#999' in candidate:
                raise ValueError('primitive_relation:broken_horizontal_symmetry')
            return original_validate(candidate, assertions)
        monkeypatch.setattr(language, 'validate_svg_assertions', validate)
    publisher = PreviewPublisher(source, output, description='Ein Kreis.')
    if unmet_relation:
        assert publisher.best_rank[0]  # Retained draft, never a certified result.
    try:
        publisher.consider(svg, target, bgr=False)
        worse = svg.replace('#999', '#777')
        publisher.consider(worse, render_svg(worse, 32, 32), bgr=False)
        color = '#999'
        assert color in output.read_text()
        assert color in (tmp_path/'manual-preview.svg').read_text()
        assert AttemptJournal(tmp_path).count == 2
    finally:
        publisher.close()
    if reuse:
        # A stale preview from a previous process must not hide the baseline.
        output.write_text(worse)
        (tmp_path/'manual-preview.svg').write_text(worse)
        restarted = PreviewPublisher(source, output, description='Ein Kreis.')
        try:
            assert '#999' in output.read_text()
            assert '#999' in (tmp_path/'manual-preview.svg').read_text()
        finally:
            restarted.close()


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
        folder = manager.folder(started['id'])
        with Image.open(folder/'source.png') as image:
            target = np.asarray(image.convert('RGB'))[:, :, ::-1].copy()
        h, w = target.shape[:2]
        baseline = render_librsvg(prepare_sample(original, w, h), w, h)
        baseline_quality = pixel_quality(target, baseline)
        phases = {}
        limit = time.monotonic()+40
        while manager.threads[-1].is_alive() and time.monotonic() < limit:
            phase = 'continuation' if (folder/'draft-console.log').exists() else 'sample'
            preview = manager.preview_file(started['id'])
            if phase not in phases and preview.is_file():
                paths = [preview, manager.export_file(started['id'])]
                for path in paths:
                    assert path and path.is_file()
                    pixels = render_librsvg(path.read_text(encoding='utf-8'), w, h)
                    measured = pixel_quality(target, pixels)
                    phases.setdefault(phase, {})[path.name] = measured
                    (tmp_path/'live-phases.json').write_text(json.dumps(phases, indent=2))
                    assert measured['normalized_mse'] <= baseline_quality['normalized_mse'] + .0001
            time.sleep(.1)
        result = manager.snapshot(started['id'])
        (tmp_path/'result-report.json').write_text(json.dumps(result, indent=2))
        assert result['status'] == 'done' and result['result'], result
        assert phases, 'No live preview was observed while the worker was running'
        paths = [folder/'result.svg', manager.preview_file(started['id']), manager.export_file(started['id'])]
        qualities = {}
        for path in paths:
            assert path and path.is_file(), str(path)
            pixels = render_librsvg(path.read_text(encoding='utf-8'), w, h)
            qualities[path.name] = pixel_quality(target, pixels)
            assert qualities[path.name]['normalized_mse'] <= baseline_quality['normalized_mse'] + .0001
        (tmp_path/'independent.json').write_text(json.dumps(qualities, indent=2))
        pixels = render_librsvg((folder/'result.svg').read_text(encoding='utf-8'), w, h)
        Image.fromarray(np.concatenate([target, baseline, pixels], axis=1)[:, :, ::-1]).resize(
            (w*18, h*6)).save(tmp_path/'original-template-result.png')
        assert sample.read_bytes() == original
    finally:
        manager.close()


@pytest.mark.parametrize('diagnostic', ['description', 'inventory', 'geometry'])
def test_active_sample_survives_fourfold_worse_result_despite_diagnostic(tmp_path, monkeypatch, diagnostic):
    from src import imageConverterPreview as preview
    sample = '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><circle cx="16" cy="16" r="10"/></svg>'
    (tmp_path/'sample.svg').write_text(sample)
    (tmp_path/'result.svg').write_text(sample.replace('r="10"', 'r="5"'))
    Image.new('RGB', (32, 32), 'white').save(tmp_path/'source.png')
    baseline = dict(passed=False, normalized_mse=.01, foreground_mse=.02,
                    foreground_iou=.8, edge_alignment=.8,
                    observed_foreground_pixels=100, output_foreground_pixels=100)
    worse = dict(baseline, normalized_mse=.04, foreground_mse=.08,
                 foreground_iou=.4, edge_alignment=.4)
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda source, path:
                        baseline if path.read_text() == sample else worse)
    monkeypatch.setattr(preview, 'standards_quality', lambda target, svg:
                        baseline if svg == sample else worse)
    for name, kind in [('result_description_error', 'description'),
                       ('result_inventory_error', 'inventory'),
                       ('result_known_geometry_error', 'geometry')]:
        monkeypatch.setattr(gui, name, lambda path, description, kind=kind:
                            'unresolved_'+kind if kind == diagnostic and path.read_text() == sample else '')
    job = dict(sample=True, sample_origin='Vorhandenes SVG', use_current_svg=True,
               result=True, status='done', width=32, height=32,
               description='Ein Kreis.', profile='explore5', quality='warning')
    gui.retain_best_preview(tmp_path, job)
    assert (tmp_path/'result.svg').read_text() == sample
    assert job['retained_start'] and job['quality'] == 'warning'
    assert not job['general_search_reference_passed']
    if diagnostic == 'description':
        assert job['description_error'] == 'unresolved_description'
    if diagnostic == 'geometry':
        assert job['known_geometry_error'] == 'unresolved_geometry'
        assert not job['geometric_draft']
