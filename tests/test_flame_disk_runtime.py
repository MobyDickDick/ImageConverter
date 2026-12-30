from pathlib import Path
import json
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterFlameDisk import fit_flame_disk
from tools.evaluate_flame_disk_recheck import symbol_semantics, evaluate
from tools.run_plan_b_variations import render, measure_quality, make_variations
from tools.review_conversion_quality import normalized_mse
from tools.deferred_flame_tests import flame_tests_deferred, REASON

pytestmark = pytest.mark.skipif(flame_tests_deferred(), reason=REASON)

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'artifacts/evaluation/flame_disk_recheck_v1'
MANIFEST = json.loads((EVIDENCE/'manifest.json').read_text(encoding='utf-8'))
DESCRIPTION = MANIFEST['description']
INDEPENDENT = (EVIDENCE/'independent.svg').read_text(encoding='utf-8')


def fit(image, description=DESCRIPTION, **kwargs):
    height, width = image.shape[:2]
    return fit_flame_disk(width, height, description=description, image=image,
                          render_fn=kwargs.get('render_fn', render),
                          error_fn=kwargs.get('error_fn', lambda a, b: normalized_mse(a, b)[0]))


def accepted(image, description=DESCRIPTION):
    result = fit(image, description)
    assert result is not None
    assert result['error'] <= result['initial_error']
    assert symbol_semantics(result['svg']) == 1
    assert measure_quality(image, result['svg'])['satisfactory']
    assert result['evaluations'] <= 1+16*len(result['parameters'])
    return result


def test_catalog_raster_is_registered_without_changing_input():
    image = cv2.imread(str(EVIDENCE/MANIFEST['cases'][0]['image']))
    original = image.copy()
    accepted(image)
    np.testing.assert_array_equal(image, original)


@pytest.mark.parametrize('count,accepted',[(17,True),(21,True),(22,False)])
def test_bounded_detailed_crowns_preserve_native_flame_semantics(count,accepted):
    points=np.array([(5,30),(4,18),(9,21),(8,10),(13,14),(14,5),(18,12),(20,3),
                     (23,11),(26,8),(28,15),(32,11),(33,20),(37,19),(36,27),(39,29),(40,32)],float)
    while len(points)<count:
        index=int(np.argmax(np.linalg.norm(np.diff(points,axis=0),axis=1)))
        points=np.insert(points,index+1,(points[index]+points[index+1])/2,axis=0)
    crown=' '.join(f'{x},{y}' for x,y in points)
    svg=('<svg width="50" height="50"><defs><linearGradient id="disk" x1="0" x2="0" y1="0" y2="1">'
         '<stop offset="0" stop-color="#ddd"/><stop offset="1" stop-color="#aaa"/></linearGradient></defs>'
         '<rect width="50" height="50" fill="white"/><circle cx="25" cy="25" r="24" fill="url(#disk)"/>'
         f'<polygon points="{crown}" fill="#c33"/>'
         '<path d="M5 29.85 L5 30 C5 38.2845 12.6109 45 22 45 C31.9414 45 40 39.1797 40 32 L40 31.85 Z" fill="#c33"/>'
         '<polygon points="16,32 15,25 20,28 22,20 24,29 28,25 29,33" fill="#fce"/>'
         '<path d="M16 31.85 L16 32 C16 36.4184 18.6863 40 22 40 C25.866 40 29 36.866 29 33 L29 32.85 Z" fill="#fce"/></svg>')
    assert bool(symbol_semantics(svg)) is accepted


@pytest.fixture
def progress_bounded_flame_registration(monkeypatch, request):
    """Keep the independent fit alive while meaningful whole-image gains arrive."""
    import math
    import sys
    import time
    original_fit = fit
    stall_seconds = request.node.get_closest_marker('per_test_timeout').kwargs['progress_stall_seconds']

    def watched_fit(image, description=DESCRIPTION, **kwargs):
        started = last_gain = time.monotonic()
        anchor, gains = math.inf, 0

        def measured_error(reference, raster):
            nonlocal anchor, last_gain, gains
            loss = normalized_mse(reference, raster)[0]
            now = time.monotonic()
            if math.isfinite(loss) and (not math.isfinite(anchor)
                    or anchor-loss >= max(1e-9, abs(anchor)*.01)):
                anchor, last_gain = loss, now
                gains += 1
            elif now-last_gain >= stall_seconds:
                pytest.fail(f'Flammenregistrierung: {stall_seconds:g} Sekunden ohne mindestens 1 % Fehlerverbesserung', pytrace=False)
            return loss

        result = original_fit(image, description, error_fn=measured_error, **kwargs)
        request.node.user_properties.extend([
            ('progress_stall_seconds', stall_seconds), ('relative_gain', .01),
            ('meaningful_measurements', gains), ('fit_seconds', time.monotonic()-started),
        ])
        return result

    monkeypatch.setattr(sys.modules[__name__], 'fit', watched_fit)


@pytest.mark.parametrize('scale,shift,color', [
    (.5, 0, '#6e3c63'),
    # Progress governs the fit; this outer cap only catches hangs.
    pytest.param(1, -4, '#a13449', marks=[
        pytest.mark.per_test_timeout(240, fail_on_timeout=True, progress_stall_seconds=30.),
    ]),
    (1, 4, '#27457b'),
    pytest.param(2, 2, '#705028', marks=[
        pytest.mark.per_test_timeout(240, fail_on_timeout=True, progress_stall_seconds=30.),
    ]),
])
def test_independent_resolution_position_and_palette(scale, shift, color, request):
    budget = request.node.get_closest_marker('per_test_timeout')
    if budget and budget.kwargs.get('progress_stall_seconds'):
        request.getfixturevalue('progress_bounded_flame_registration')
    root = ET.fromstring(INDEPENDENT)
    root.set('width', str(104*scale)); root.set('height', str(100*scale))
    for element in list(root)[-4:]:
        if element.get('fill') == '#713e9d':
            element.set('fill', color)
    group = ET.Element('{http://www.w3.org/2000/svg}g', transform=f'translate({shift} 0)')
    for element in list(root)[1:]:
        root.remove(element); group.append(element)
    root.append(group)
    accepted(render(ET.tostring(root, encoding='unicode'), round(104*scale), round(100*scale)))


@pytest.mark.parametrize('case', [
    pytest.param(case, marks=pytest.mark.per_test_timeout(
        240, fail_on_timeout=True, progress_stall_seconds=30.))
    if case['case_id'] in {'probe_08','probe_11','probe_12','probe_14'} else case
    for case in make_variations(INDEPENDENT, DESCRIPTION, 20261014)
], ids=lambda c: c['case_id'])
def test_independent_subpixel_variations(case, request):
    budget = request.node.get_closest_marker('per_test_timeout')
    if budget and budget.kwargs.get('progress_stall_seconds'):
        request.getfixturevalue('progress_bounded_flame_registration')
    accepted(render(case['svg'], case['width'], case['height']), case['description'])


@pytest.mark.parametrize('mutation', ['no_inner', 'no_outer', 'no_disk', 'smooth',
                                    'upside_down', 'detached', 'extra_mark', 'gap'])
def test_incompatible_raster_evidence_is_rejected(mutation):
    root = ET.fromstring(INDEPENDENT)
    disk, outer, bowl, inner, inner_bowl = list(root)[-5:]
    if mutation == 'no_inner':
        root.remove(inner); root.remove(inner_bowl)
    elif mutation == 'no_outer':
        root.remove(outer); root.remove(bowl)
    elif mutation == 'no_disk':
        root.remove(disk)
    elif mutation == 'smooth':
        outer.set('points', '29,61 49,15 71,61')
    elif mutation == 'upside_down':
        for element in (outer, bowl, inner, inner_bowl):
            element.set('transform', 'rotate(180 50 48)')
    elif mutation == 'detached':
        ET.SubElement(root, 'rect', x='1', y='1', width='5', height='5', fill='#000000')
    elif mutation == 'extra_mark':
        ET.SubElement(root, 'rect', x='33', y='58', width='4', height='5', fill='#000000')
    else:
        ET.SubElement(root, 'rect', x='20', y='45', width='60', height='4', fill='#ffffff')
    assert fit(render(ET.tostring(root, encoding='unicode'), 104, 100)) is None


@pytest.mark.parametrize('description', ['Ein Kreis.', DESCRIPTION+' Zusätzlich eine Linie.',
                                       DESCRIPTION+' ohne Flamme.', DESCRIPTION+' nicht aufrecht.',
                                       DESCRIPTION.replace('vertikal', 'waagerecht'),
                                       DESCRIPTION.replace('kleinere helle', 'weitere dunkle')])
def test_conflicting_descriptions_do_not_register(description):
    assert fit(render(INDEPENDENT, 104, 100), description) is None


@pytest.mark.parametrize('failure', ['render', 'nan_error', 'infinite_error', 'dimensions', 'nan_image'])
def test_invalid_inputs_and_measurements_are_rejected(failure):
    image = render(INDEPENDENT, 104, 100)
    kwargs = {}
    if failure == 'render':
        kwargs['render_fn'] = lambda *args: None
    elif failure.endswith('_error'):
        kwargs['error_fn'] = lambda *args: float('nan' if failure == 'nan_error' else 'inf')
    elif failure == 'dimensions':
        image = image[:, :, :2]
    else:
        image = image.astype(float); image[0, 0, 0] = np.nan
    assert fit(image, **kwargs) is None


def test_semantic_gate_rejects_raster_copy_missing_bowl_and_unenclosed_flame():
    assert symbol_semantics(INDEPENDENT) == 1
    root = ET.fromstring(INDEPENDENT)
    root.remove(list(root)[-1])
    assert symbol_semantics(ET.tostring(root, encoding='unicode')) == 0
    ET.SubElement(root, 'image', href='fake.png')
    assert symbol_semantics(ET.tostring(root, encoding='unicode')) == 0
    root = ET.fromstring(INDEPENDENT)
    list(root)[-2].set('points', '1,1 2,3 3,1 4,3 5,1')
    assert symbol_semantics(ET.tostring(root, encoding='unicode')) == 0


def test_saved_cli_evidence_passes_unchanged_gates():
    report = evaluate(MANIFEST, EVIDENCE)
    assert all(c['satisfactory'] and not c['regressed_metrics']
               for c in report['satisfaction_gate']['cases'])
    assert all(c['satisfactory'] for c in report['strict_pixel_gates'].values())


def test_catalogs_contain_the_same_self_contained_description():
    for directory in ('descriptions', 'images_to_convert'):
        root = ET.parse(ROOT/'artifacts'/directory/'Finale_Wurzelformen_V3.xml')
        entry = next(e for e in root.iter('entry') if e.get('key') == 'b_heating1')
        assert entry.findtext('beschreibung') == DESCRIPTION


@pytest.mark.per_test_timeout(60, fail_on_timeout=True)
def test_large_catalog_flame_passes_both_renderers_with_original_cli_budget(tmp_path, monkeypatch, request):
    from tools.evaluate_adaptive_catalogue import run_case, journal
    # Match the frozen adaptive-catalogue workflow renderer configuration.
    monkeypatch.setenv("IMAGE_CONVERTER_ISOLATE_SVG_RENDER", "0")
    manifest = json.loads((ROOT/'artifacts/evaluation/adaptive_catalogue_v1/manifest.json').read_text(encoding='utf-8'))
    case = next(c for c in manifest['cases'] if c['name']=='GE0204_L')
    assert (manifest['seconds'], manifest['render_budget'], manifest['seed']) == (20.,448,42)
    record = run_case(case,'learned',ROOT,tmp_path/'conversion',tmp_path/'memory.sqlite3',manifest)
    assert record['passed'], record['failures']
    assert record['semantics']
    assert record['quality']['satisfactory'] and record['independent_quality']['satisfactory']
    assert all(gate['passed'] for gate in record['native_constraints'].values())
    assert record['renderings'] <= 448

    events = journal(tmp_path/'conversion/output/search/progress.jsonl')
    contracts = [e for e in events if e.get('event')=='registration_contract'
                 and e.get('model')=='raster_flame_disk_registration']
    gains = [e for e in events if e.get('event')=='registration_objective_progress'
             and e.get('source')=='raster_flame_disk_registration']
    assert contracts and all(e['stall_seconds']==2. for e in contracts)
    assert len(gains)>=2 and gains[-1]['objective_loss']<gains[0]['objective_loss']
    request.node.user_properties.extend([
        ('meaningful_measurements',len(gains)), ('stall_seconds',2.),
        ('initial_objective',gains[0]['objective_loss']),
        ('final_objective',gains[-1]['objective_loss']),
        ('renderings',record['renderings']), ('render_budget',448),
    ])
