"""Complete native inventories compete without catalog or symbol-family rules."""
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src import imageConverterGui as gui
from src.imageConverterDraftSearch import declared_program, hypotheses, search
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
from tools.evaluate_svg_text_baseline import render_librsvg

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION = 'Grauer Kreis mit hellgrauem Hintergrund. Im Kreis ist "P" geschrieben.'


@pytest.mark.parametrize('backing,ink', [(222, (116,116,116)), (80, (230,230,230)),
                                      (222, (35,60,180))])
def test_thin_line_starts_observe_their_local_paint_on_a_large_surface(backing, ink):
    image = np.full((128,128,3),255,dtype=np.uint8)
    cv2.rectangle(image,(8,8),(119,119),(backing,)*3,-1)
    cv2.line(image,(24,64),(104,64),ink,2,cv2.LINE_AA)
    candidates = hypotheses(image,'Ein Rechteck und eine Linie.',np.random.default_rng(17))
    observed = [values[index,9:12][::-1]*255 for program,values in candidates
                for index,obj in enumerate(program['objects']) if obj['kind']=='line']
    assert observed
    assert min(np.max(abs(color-np.asarray(ink))) for color in observed) < 25


def test_original_sentence_declares_the_letter_and_never_a_circle_only_scene():
    assertions = description_assertions(DESCRIPTION)
    assert assertions['objects'] == dict(circle=1, text=1)
    assert assertions['labels'] == ['P']
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert/SE0120.jpg'))
    candidates = hypotheses(image, DESCRIPTION, np.random.default_rng(17))
    assert candidates
    for program, values in candidates:
        assert [obj['kind'] for obj in program['objects']] == ['circle', 'text']
        assert program['objects'][1]['label'] == 'P'


def run_search(image, description, seconds, tmp_path, seed=17):
    observations = []
    report = search(image, description, deadline=time.time()+seconds, seed=seed,
        consider=lambda svg, quality: observations.append((svg, quality)), progress=lambda _: None)
    assert observations
    svg, quality = observations[-1]
    (tmp_path/'result.svg').write_text(svg, encoding='utf-8')
    (tmp_path/'search.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    cv2.imwrite(str(tmp_path/'original.png'), image)
    independent = render_librsvg(svg, image.shape[1], image.shape[0])
    cv2.imwrite(str(tmp_path/'independent.png'), independent)
    (tmp_path/'quality.json').write_text(json.dumps(pixel_quality(image, independent), indent=2))
    validate_svg_assertions(svg, description_assertions(description))
    assert all(count > 0 for count in report['element_evaluations'].values()), report
    assert report['operators']['coordinate'] > 0 and report['operators']['restart'] > 0
    return svg, quality, pixel_quality(image, independent)


@pytest.mark.per_test_timeout(40, fail_on_timeout=True)
def test_reported_image_passes_through_the_general_search(tmp_path):
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert/SE0120.jpg'))
    svg, quality, independent = run_search(image, DESCRIPTION, 25, tmp_path)
    assert quality['passed'], quality
    assert independent['passed'], independent
    assert ''.join(ET.fromstring(svg).itertext()).strip() == 'P'


@pytest.mark.parametrize('shape,label,size', [('circle','R',64), ('rect','K',80)])
@pytest.mark.per_test_timeout(40, fail_on_timeout=True)
def test_independent_shapes_and_unseen_labels(shape, label, size, tmp_path):
    fill, rim, ink = (('#e8e8e8','#999999','#555555') if shape == 'circle'
                      else ('#e0e8d9','#57735a','#46356b'))
    primitive = (f'<circle cx="{size*.49}" cy="{size*.51}" r="{size*.39}"' if shape == 'circle'
                 else f'<rect x="{size*.12}" y="{size*.13}" width="{size*.76}" height="{size*.73}"')
    source = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
              f'<rect width="{size}" height="{size}" fill="white"/>{primitive} fill="{fill}" stroke="{rim}" stroke-width="{size*.025}"/>'
              f'<text x="{size*.5}" y="{size*.65}" font-family="Arial" font-weight="400" font-size="{size*.4}" text-anchor="middle" fill="{ink}">{label}</text></svg>')
    image = render_librsvg(source,size,size)
    description = ('Ein Kreis.' if shape == 'circle' else 'Ein Rechteck.') + f' Beschriftung "{label}".'
    _, quality, independent = run_search(image, description, 25, tmp_path)
    report=json.loads((tmp_path/'search.json').read_text(encoding='utf-8'))
    assert report['operators']['anchored_resize']>0,report
    assert quality['passed'], quality
    assert independent['passed'], independent


def test_every_object_in_a_mixed_inventory_gets_searched(tmp_path):
    description = 'Ein Kreis, ein Rechteck und zwei Linien. Beschriftung "X".'
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert/SE0120.jpg'))
    program = declared_program(description)
    assert [obj['kind'] for obj in program['objects']] == ['circle','rect','line','line','text']
    run_search(image, description, 6, tmp_path)


def test_an_already_passing_model_still_competes_with_the_general_search(tmp_path, monkeypatch):
    source = ('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32">'
              '<rect width="32" height="32" fill="white"/>'
              '<circle cx="16" cy="16" r="11" fill="#e8e8e8" stroke="#999" stroke-width="1.3"/></svg>')
    image = render_librsvg(source,32,32)
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    monkeypatch.setitem(gui.PROFILES, 'quick', (2,8))
    collected = []
    def passing_first_phase(folder, job, code):
        (folder/'result.svg').write_text(source,encoding='utf-8')
        job.update(status='done',result=True,quality='passed')
        collected.append(True)
    monkeypatch.setattr(gui, 'collect_result', passing_first_phase)
    jobs = gui.Jobs(tmp_path/'jobs'); jobs.project_directory = tmp_path/'project'
    try:
        upload = jobs.upload('anonymous.png',cv2.imencode('.png',image)[1].tobytes())
        jobs.start(upload['id'],'Ein Kreis.','quick',seed=17,use_current_svg=False)
        jobs.threads[-1].join(15)
        assert collected
        folder = jobs.folder(upload['id'])
        report = json.loads((folder/'geometric-draft.json').read_text())
        assert report['element_evaluations']['circle_0'] > 0, report
        assert jobs.snapshot(upload['id'])['status'] == 'done'
    finally:
        jobs.close()


@pytest.mark.parametrize('seed', [17, 17422043362057672654])
@pytest.mark.per_test_timeout(155, fail_on_timeout=True)
def test_real_gui_worker_preserves_and_searches_both_elements(tmp_path, monkeypatch, seed):
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    jobs = gui.Jobs(tmp_path/'jobs'); jobs.project_directory = tmp_path/'project'
    try:
        upload = jobs.upload('anonymous.jpg', (ROOT/'artifacts/images_to_convert/SE0120.jpg').read_bytes())
        jobs.start(upload['id'], DESCRIPTION, 'normal', seed=seed, use_current_svg=False)
        jobs.threads[-1].join(145)
        result = jobs.snapshot(upload['id'])
        (tmp_path/'job.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        assert result['status'] == 'done' and result['result'], result
        svg = (jobs.folder(upload['id'])/'result.svg').read_text(encoding='utf-8')
        (tmp_path/'result.svg').write_text(svg, encoding='utf-8')
        validate_svg_assertions(svg, description_assertions(DESCRIPTION))
        report = json.loads((jobs.folder(upload['id'])/'geometric-draft.json').read_text())
        assert all(count > 0 for count in report['element_evaluations'].values()), report
        original = cv2.imread(str(ROOT/'artifacts/images_to_convert/SE0120.jpg'))
        quality = pixel_quality(original, render_librsvg(svg,25,25))
        (tmp_path/'independent-quality.json').write_text(json.dumps(quality,indent=2))
        assert quality['passed'], quality
    finally:
        jobs.close()
