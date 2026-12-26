"""Counterexamples from the critical review of tiny/blurred line evidence."""
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.iCCModules import imageCompositeConverterLineEvidence as lines


def fixed_segments(monkeypatch, segments):
    monkeypatch.setattr(lines,'_detect',lambda gray: np.asarray(segments,dtype=float).reshape(-1,2,2))
    lines._cached.cache_clear()


@pytest.mark.parametrize('size',[8,12,20,32])
@pytest.mark.parametrize('blur',[0.,.7])
def test_tiny_blurred_line_is_detected_or_retained_as_unresolved(monkeypatch,size,blur):
    source = np.full((size,size,3),230,dtype='uint8')
    y = size//2
    cv2.line(source,(2,y),(size-3,y),(100,100,100),1,cv2.LINE_AA)
    if blur:
        source = cv2.GaussianBlur(source,(3,3),blur)
    evidence = lines.LineEvidence(source)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
           f'<line x1="2" y1="{y}" x2="{size-3}" y2="{y}" stroke="#646464"/></svg>')
    if any(line['reliable_geometry'] for line in evidence.lines):
        assert not evidence.measure(np.full_like(source,230))['passed']
    else:
        guard = lines.UnresolvedTemplateLines(source,svg)
        assert guard.unresolved
        assert guard.error(svg.replace('stroke="#646464"','stroke="#e6e6e6"'))


def test_close_parallel_lines_are_not_merged(monkeypatch):
    fixed_segments(monkeypatch,[[3,7,16,7],[3,8.5,16,8.5]])
    source = np.full((22,22,3),230,dtype='uint8')
    source[7,3:17] = 90
    source[9,3:17] = 100
    evidence = lines.LineEvidence(source)
    assert len(evidence.lines) == 2


def test_removing_half_a_line_fails_local_section_gate(monkeypatch):
    fixed_segments(monkeypatch,[[10,24,86,24]])
    source = np.full((48,96,3),230,dtype='uint8')
    source[23:26,10:87] = 90
    candidate = source.copy()
    candidate[:,50:] = 230
    result = lines.LineEvidence(source).measure(candidate)
    assert not result['passed'] and result['loss'] > .9


def test_equal_brightness_coloured_line_cannot_disappear():
    source = np.full((32,32,3),(180,90,90),dtype='uint8')
    source[15:17,4:28] = (90,180,90)
    evidence = lines.LineEvidence(source)
    assert evidence.lines
    assert not evidence.measure(np.full_like(source,(180,90,90)))['passed']


BASE = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
        '<circle cx="20" cy="20" r="17" fill="#eeeeee" stroke="gray"/>'
        '<line x1="8" y1="20" x2="32" y2="20" stroke="#666666" stroke-width="2"/>'
        '</svg>')


@pytest.mark.parametrize('fault',['cover','translucent_cover','matching_backing','outside','shrink','hidden','dashed','clip'])
def test_undetected_line_cannot_vanish_with_unchanged_ink_ratio(monkeypatch,fault):
    fixed_segments(monkeypatch,[])
    guard = lines.UnresolvedTemplateLines(np.full((40,40,3),238,dtype='uint8'),BASE)
    root = ET.fromstring(BASE)
    line = root[-1]
    if fault in {'cover','translucent_cover'}:
        cover=ET.SubElement(root,'rect',x='0',y='0',width='40',height='40',fill='white')
        if fault == 'translucent_cover':
            cover.set('fill-opacity','.999')
    elif fault == 'matching_backing':
        root[0].set('fill','#666666')
    elif fault == 'outside':
        line.set('transform','translate(100 0)')
    elif fault == 'shrink':
        line.set('transform','translate(20 20) scale(.001) translate(-20 -20)')
    elif fault == 'hidden':
        line.set('visibility','hidden')
    elif fault == 'dashed':
        line.set('stroke-dasharray','0 100')
    else:
        line.set('clip-path','url(#empty)')
        defs = ET.SubElement(root,'defs')
        ET.SubElement(defs,'clipPath',id='empty')
    assert not guard.error(BASE)
    assert guard.error(ET.tostring(root,encoding='unicode'))


def test_two_undetected_lines_cannot_collapse_into_coincident_elements(monkeypatch):
    fixed_segments(monkeypatch,[])
    svg = BASE.replace('</svg>','<line x1="8" y1="25" x2="32" y2="25" stroke="#666666" stroke-width="2"/></svg>')
    guard = lines.UnresolvedTemplateLines(np.full((40,40,3),238,dtype='uint8'),svg)
    assert guard.error(svg.replace('y1="25"','y1="20"').replace('y2="25"','y2="20"'))


def test_tiny_detector_coordinates_use_pixel_centres(monkeypatch):
    class Detector:
        def detect(self,gray):
            assert gray.shape == (40,40)
            return np.array([[[9.5,13.5,29.5,13.5]]],dtype='float32'),None,None,None
    monkeypatch.setattr(cv2,'createLineSegmentDetector',lambda *args:Detector())
    assert np.allclose(lines._detect(np.zeros((10,10),dtype='uint8')),[[[2,3],[7,3]]])


def test_signal_free_source_cannot_authorize_shrinking_the_entire_line(monkeypatch):
    fixed_segments(monkeypatch,[])
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><line x1="8" y1="20" x2="32" y2="20" stroke="gray" stroke-width="2"/></svg>'
    guard = lines.UnresolvedTemplateLines(np.full((40,40,3),238,dtype='uint8'),svg)
    assert guard.error(svg.replace('<line ','<line transform="translate(20 20) scale(.001) translate(-20 -20)" '))


def test_empty_description_cannot_disable_template_geometry_protection(tmp_path,monkeypatch):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    reference=tmp_path/'reference.svg'
    reference.write_text(BASE,encoding='utf-8')
    assert gui.result_known_geometry_error(reference,'') == ''


def test_delivery_boundary_checks_uncertain_line_visibility(tmp_path,monkeypatch):
    from src import imageConverterGui as gui
    fixed_segments(monkeypatch,[])
    reference=tmp_path/'reference.svg'; reference.write_text(BASE,encoding='utf-8')
    candidate=tmp_path/'candidate.svg'
    candidate.write_text(BASE.replace('</svg>','<rect width="40" height="40" fill="white"/></svg>'),encoding='utf-8')
    assert gui.template_structure_error(tmp_path/'missing-source.png',reference,candidate,40,40)


def test_strong_neighbour_cannot_hide_erasure_of_a_weak_detected_line(monkeypatch):
    fixed_segments(monkeypatch,[[3,9,28,9],[3,11,28,11]])
    source=np.full((24,32,3),230,dtype='uint8')
    source[9,3:29]=30
    source[11,3:29]=200
    candidate=source.copy();candidate[11]=230
    result=lines.LineEvidence(source).measure(candidate)
    assert not result['passed'] and result['lines'][1]['loss'] > .5


def test_native_acceptance_callback_cannot_override_missing_line_evidence(monkeypatch):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
    from src.iCCModules.imageCompositeConverterNativeSearch import continue_native_search
    from src.iCCModules import imageCompositeConverterVectorPolish as polish
    fixed_segments(monkeypatch,[[8,20,32,20]])
    source=np.full((40,40,3),238,dtype='uint8');source[20,8:33]=102
    seed='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><line x1="8" y1="20" x2="32" y2="20" stroke="#666666"/></svg>'
    erased=seed.replace('#666666','#eeeeee')
    blank=np.full_like(source,238)
    def render(svg,w,h):
        return source.copy() if '#666666' in svg else blank.copy()
    monkeypatch.setattr(polish,'polish_generated_svg',lambda *a,**k:dict(svg=erased,rendered=blank,error=0.,improved=True))
    session=ImageSearch(SearchPolicy(seconds=2,max_seconds=2))
    with image_search(session):
        session.bind_reference(source)
        result=continue_native_search(seed,source,render,acceptance_fn=lambda svg:True)
    assert result['svg'] == seed
