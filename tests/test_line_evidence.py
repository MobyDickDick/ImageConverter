"""Prepared general line-detection and structural-selection regressions."""
import time
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.iCCModules import imageCompositeConverterLineEvidence as lines


def detector(monkeypatch, segments):
    class Detector:
        def detect(self, image):
            found = np.asarray(segments, dtype='float32').reshape(-1, 1, 4) if segments else None
            return found, None, None, None
    monkeypatch.setattr(cv2, 'createLineSegmentDetector', lambda *args: Detector())


def raster(background=235, ink=90, width=2, size=96):
    image = np.full((size, size, 3), background, dtype='uint8')
    cv2.line(image, (12, 48), (84, 48), (ink,)*3, width, cv2.LINE_AA)
    return image


@pytest.mark.parametrize('ink,background', [(90,235), (240,80), (170,205)])
def test_detects_blurred_dark_light_and_low_contrast_lines(ink, background):
    image = cv2.GaussianBlur(raster(background,ink), (3,3), .7)
    evidence = lines.LineEvidence(image)
    assert evidence.lines
    assert evidence.measure(image)['passed']
    erased = np.full_like(image, background)
    assert not evidence.measure(erased)['passed']


@pytest.mark.parametrize('fault', ['erased','faded','shifted','thinned'])
def test_each_source_line_has_its_own_profile_loss(monkeypatch, fault):
    detector(monkeypatch, [[12,48,84,48]])
    source = raster(width=4)
    evidence = lines.LineEvidence(source)
    candidate = source.copy()
    if fault == 'erased':
        candidate[:] = 235
    elif fault == 'faded':
        candidate = raster(ink=225,width=4)
    elif fault == 'shifted':
        candidate[:] = 235
        cv2.line(candidate, (12,60), (84,60), (90,)*3, 4, cv2.LINE_AA)
    else:
        candidate = raster(width=1)
    assert evidence.measure(source)['loss'] == 0
    assert evidence.measure(candidate)['loss'] > .1


def test_one_missing_line_is_not_diluted_by_canvas_area(monkeypatch):
    detector(monkeypatch, [[12,48,84,48]])
    source = raster(size=512)
    evidence = lines.LineEvidence(source)
    result = evidence.measure(np.full_like(source,235))
    assert result['loss'] > .9
    assert not result['passed']


def test_one_preserved_line_cannot_hide_another_missing_line(monkeypatch):
    detector(monkeypatch, [[12,30,84,30],[12,66,84,66]])
    source = np.full((96,96,3),235,dtype='uint8')
    for y in (30,66):
        cv2.line(source,(12,y),(84,y),(90,90,90),2,cv2.LINE_AA)
    candidate = source.copy()
    candidate[60:73] = 235
    evidence = lines.LineEvidence(source)
    result = evidence.measure(candidate)
    assert len(result['lines']) == 2
    assert not result['passed'] and result['loss'] > .5


def test_channel_order_does_not_change_line_measurement(monkeypatch):
    detector(monkeypatch, [[12,48,84,48]])
    source = raster()
    source[:,:,0] //= 2
    evidence = lines.LineEvidence(source)
    reversed_evidence = lines.LineEvidence(source[:,:,::-1])
    assert evidence.measure(source)['loss'] == reversed_evidence.measure(source[:,:,::-1])['loss'] == 0


def test_straight_polygon_edges_are_evidence_too(monkeypatch):
    detector(monkeypatch, [[16,32,80,32]])
    image = np.full((96,96,3),240,dtype='uint8')
    cv2.rectangle(image,(16,32),(80,72),(100,100,100),2)
    evidence = lines.LineEvidence(image)
    assert evidence.lines
    assert not evidence.measure(np.full_like(image,240))['passed']


SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96">'
       '<line x1="12" y1="48" x2="84" y2="48" stroke="#5a5a5a" stroke-width="2"/></svg>')


@pytest.mark.parametrize('attribute,value', [('stroke-width','0.001'),
    ('stroke','#ebebeb'),('stroke-opacity','0')])
def test_failed_detection_preserves_unresolved_template_ink(monkeypatch, attribute, value):
    detector(monkeypatch, [])
    lines._cached.cache_clear()
    guard = lines.UnresolvedTemplateLines(np.full((96,96,3),235,dtype='uint8'),SVG)
    assert guard.unresolved == [0]
    assert not guard.error(SVG)
    root = ET.fromstring(SVG)
    root[0].set(attribute,value)
    assert guard.error(ET.tostring(root,encoding='unicode'))


def test_unresolved_ink_survives_shared_pose(monkeypatch):
    detector(monkeypatch, [])
    lines._cached.cache_clear()
    guard = lines.UnresolvedTemplateLines(np.full((96,96,3),235,dtype='uint8'),SVG)
    root = ET.fromstring(SVG)
    group = ET.Element('{http://www.w3.org/2000/svg}g',transform='translate(25 -5) rotate(25)')
    group.append(root[0]); root.remove(root[0]); root.append(group)
    assert not guard.error(ET.tostring(root,encoding='unicode'))


@pytest.mark.parametrize('backdrop', ['', '<rect width="96" height="96" fill="white"/>'])
def test_unresolved_connectors_keep_their_relative_scale_during_rigid_pose(monkeypatch,backdrop):
    from src.iCCModules.imageCompositeConverterSampleAlignment import orient_assembly
    detector(monkeypatch,[])
    lines._cached.cache_clear()
    reference = np.full((96,96,3),235,np.uint8)
    reference[10,10] = 234
    svg = ('<svg width="96" height="96" viewBox="0 0 96 96">'+backdrop+
           '<rect x="20" y="20" width="56" height="56" fill="#aaaaaa"/>'
           '<line x1="25" y1="48" x2="70" y2="48" stroke="black" stroke-width="2"/>'
           '<line x1="40" y1="25" x2="40" y2="70" stroke="blue" stroke-width="2"/></svg>')
    guard = lines.UnresolvedTemplateLines(reference,svg)
    assert len(guard.unresolved)==2
    posed = orient_assembly(ET.fromstring(svg),96,96,sx=.8,sy=.8,angle=25)
    assert not guard.error(ET.tostring(posed,encoding='unicode'))
    assert guard.error(svg.replace('x2="70"','x2="60"'))
    assert guard.error(svg.replace('stroke="blue"','stroke="#eeeeee"'))


def test_detected_lines_have_no_template_width_or_color_floor(monkeypatch):
    detector(monkeypatch, [[12,48,84,48]])
    lines._cached.cache_clear()
    guard = lines.UnresolvedTemplateLines(raster(),SVG)
    assert guard.unresolved == []
    assert not guard.error(SVG.replace('stroke-width="2"','stroke-width="0.001"'))
    # Visibility is decided by rendered source-profile evidence, not this guard.


def test_local_line_fitter_adjusts_endpoint_with_shared_objective():
    observed = []
    class Session:
        def reason(self):
            return None
    def consider(svg):
        x = float(ET.fromstring(svg)[0].get('x1'))
        observed.append(x)
        return (x-14)**2
    lines.fit_native_lines(SVG,consider,deadline=time.monotonic()+10,session=Session())
    assert 14 in observed


def test_structural_selection_rejects_line_erasure_despite_lower_global_mse(monkeypatch):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
        vector_candidate_quality, vector_quality_improves, vector_quality_score)
    detector(monkeypatch, [[12,48,84,48]])
    source = raster(size=512)
    evidence = lines.LineEvidence(source)
    monkeypatch.setattr(lines,'line_evidence',lambda image: evidence)
    before = np.clip(source.astype(int)-10,0,255).astype('uint8')
    erased = np.full_like(source,235)
    old = vector_candidate_quality(source,before,SVG)
    new = vector_candidate_quality(source,erased,SVG)
    assert new['normalized_mse'] < old['normalized_mse']
    assert new['line_structure']['loss'] > old['line_structure']['loss']
    assert not new['passed']
    assert vector_quality_score(new) > vector_quality_score(old)
    assert not vector_quality_improves(new,old)


def test_empty_source_does_not_invent_line_constraints(monkeypatch):
    detector(monkeypatch, [])
    image = np.full((64,64,3),220,dtype='uint8')
    result = lines.LineEvidence(image).measure(image)
    assert not result['supported'] and result['passed'] and result['loss'] == 0


def test_curved_svg_does_not_turn_lsd_chords_into_line_constraints(monkeypatch):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality

    source = np.full((96,96,3),240,dtype='uint8')
    cv2.circle(source, (48,48), 30, (100,100,100), -1)
    monkeypatch.setattr(lines, 'line_evidence',
                        lambda image: (_ for _ in ()).throw(AssertionError('line evidence should be skipped')))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96">'
           '<circle cx="48" cy="48" r="30" fill="#646464"/></svg>')
    quality = vector_candidate_quality(source, source, svg)
    assert quality['line_structure']['passed']
