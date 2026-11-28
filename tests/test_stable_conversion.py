"""Reported originals keep their declared construction across search phases."""
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.imageConverterDraft import draft
from src.imageConverterDraftSearch import hypotheses
from src.imageConverterSample import render_svg
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
from tools.evaluate_svg_text_baseline import render_librsvg

ROOT = Path(__file__).resolve().parents[1]
NAMES = ['AC0160_L.jpg', 'AC0120_S.jpg', 'AC0130.jpg', 'AC0202_L_sia.jpg']


def description(name):
    return next(e.get('beschreibung') for e in ET.parse(
        ROOT/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild') if e.text == name)


@pytest.mark.parametrize('name', NAMES)
def test_composite_inventory_never_becomes_an_inferred_scene(name):
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert'/name))
    # These inventories contain owned diagonals or subdivisions. The generic
    # primitive compiler must defer them instead of guessing other objects.
    assert hypotheses(image, description(name), np.random.default_rng(17)) == []


def test_new_phase_cannot_bypass_the_preview_incumbent(tmp_path, monkeypatch):
    from PIL import Image
    from src import imageConverterDraftSearch as general
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules import imageCompositeConverterPartitionedRhombus as partition
    from src.iCCModules import imageCompositeConverterTwoWayValve as valve
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32">'
           '<circle cx="16" cy="16" r="10" fill="#777"/></svg>')
    Image.fromarray(render_svg(svg,32,32)).save(tmp_path/'source.png')
    preview = tmp_path/'live-preview.svg'; preview.write_text(svg)
    monkeypatch.setattr(runtime, 'scene_reconstruction_fitters', lambda: ())
    monkeypatch.setattr(partition, 'fit_partitioned_rhombus', lambda *a, **k: None)
    monkeypatch.setattr(valve, 'fit_two_way_valve', lambda *a, **k: None)
    wrong = svg.replace('circle cx="16" cy="16" r="10"', 'rect x="6" y="6" width="20" height="20"')
    def search(*a, consider, **k):
        consider(wrong, dict(passed=False, normalized_mse=0., foreground_mse=0.,
            foreground_iou=1., edge_alignment=1.))
        return {}
    monkeypatch.setattr(general, 'search', search)
    draft(tmp_path/'source.png',tmp_path/'geometric-draft.svg',
          deadline=time.time()+3,description='Ein Kreis.')
    assert preview.read_text() == svg


@pytest.mark.parametrize('name', NAMES)
@pytest.mark.per_test_timeout(65, fail_on_timeout=True)
def test_original_native_draft_and_independent_renderer(name, tmp_path, monkeypatch):
    from PIL import Image
    source = tmp_path/'source.png'
    with Image.open(ROOT/'artifacts/images_to_convert'/name) as image:
        image.convert('RGB').save(source)
    output = tmp_path/'geometric-draft.svg'
    monkeypatch.setenv('ICC_GUI_PREVIEW_SOURCE',str(source))
    monkeypatch.setenv('ICC_GUI_PREVIEW_OUTPUT',str(tmp_path/'live-preview.svg'))
    text = description(name)
    (tmp_path/'description.txt').write_text(text,encoding='utf-8')
    monkeypatch.setenv('ICC_GUI_PREVIEW_DESCRIPTION_FILE',str(tmp_path/'description.txt'))
    report = draft(source,output,deadline=time.time()+45,description=text,seed=17)
    (tmp_path/'report.json').write_text(json.dumps(report,indent=2))
    assert output.is_file(), report
    svg = output.read_text(encoding='utf-8')
    validate_svg_assertions(svg,description_assertions(text))
    original = cv2.imread(str(source)); h,w = original.shape[:2]
    independent = render_librsvg(svg,w,h)
    cv2.imwrite(str(tmp_path/'independent.png'),independent)
    quality = pixel_quality(original,independent)
    (tmp_path/'independent-quality.json').write_text(json.dumps(quality,indent=2))
    assert quality['passed'], quality

