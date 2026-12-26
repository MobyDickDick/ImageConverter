"""Original-pixel confidence and antialiasing must not conceal lost ink."""
import cv2
import numpy as np

from src.iCCModules import imageCompositeConverterLineEvidence as lines


def test_sub_three_pixel_fragment_remains_uncertain_and_template_protected(monkeypatch):
    monkeypatch.setattr(lines,'_detect',lambda gray:np.array([[[2,4],[4,4]]],dtype=float))
    lines._cached.cache_clear()
    source=np.full((8,8,3),230,dtype='uint8');source[4,2:5]=90
    evidence=lines.LineEvidence(source)
    result=evidence.measure(np.full_like(source,230))
    assert not result['supported'] and result['uncertain_segments']==1
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><line x1="2" y1="4" x2="4" y2="4" stroke="#5a5a5a"/></svg>'
    guard=lines.UnresolvedTemplateLines(source,svg)
    assert guard.unresolved==[0]
    assert guard.error(svg.replace('#5a5a5a','#e6e6e6'))


def test_half_pixel_antialiasing_tolerance_preserves_real_line_but_rejects_erasure(monkeypatch):
    monkeypatch.setattr(lines,'_detect',lambda gray:np.array([[[4,16],[35,16]]],dtype=float))
    sharp=np.full((32,40,3),230,dtype='uint8')
    cv2.line(sharp,(4,16),(35,16),(90,90,90),2,cv2.LINE_AA)
    source=cv2.GaussianBlur(sharp,(3,3),.5)
    evidence=lines.LineEvidence(source)
    assert evidence.measure(sharp)['passed']
    assert not evidence.measure(np.full_like(sharp,230))['passed']


def test_antialiasing_tolerance_cannot_certify_an_almost_faded_line(monkeypatch):
    monkeypatch.setattr(lines,'_detect',lambda gray:np.array([[[4,16],[35,16]]],dtype=float))
    source=np.full((32,40,3),230,dtype='uint8')
    cv2.line(source,(4,16),(35,16),(90,90,90),2,cv2.LINE_AA)
    faded=np.full_like(source,230)
    cv2.line(faded,(4,16),(35,16),(225,225,225),2,cv2.LINE_AA)
    assert not lines.LineEvidence(source).measure(faded)['passed']


def test_fixing_one_line_cannot_pay_for_losing_an_already_supported_line():
    from copy import deepcopy
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_improves
    old=dict(normalized_mse=.01,foreground_mse=.02,foreground_iou=.7,edge_alignment=.7,passed=False,
             line_structure=dict(loss=.775,violation=.5,lines=[
                 dict(points=[[0,0],[10,10]],loss=.1,reliable=True),
                 dict(points=[[20,0],[30,10]],loss=1.,reliable=True)]))
    new=deepcopy(old)
    new.update(normalized_mse=.001,foreground_mse=.002,foreground_iou=.95,edge_alignment=.95)
    new['line_structure'].update(loss=.75)
    new['line_structure']['lines'][0]['loss']=1.
    new['line_structure']['lines'][1]['loss']=0.
    assert not vector_quality_improves(new,old)
    new['line_structure'].update(loss=.1,violation=0.)
    new['line_structure']['lines'][0]['loss']=.2
    assert vector_quality_improves(new,old)


def test_reported_ac0203_photo_detects_both_inner_lines_and_rejects_their_erasure():
    from pathlib import Path
    source=cv2.imread(str(Path(__file__).resolve().parents[1]/'artifacts/images_to_convert/AC0203.jpg'))
    assert source is not None
    evidence=lines.LineEvidence(source)
    h,w=source.shape[:2];center=np.array([w/2,h/2])
    inner=[line for line in evidence.lines if line['reliable_geometry']
           and np.linalg.norm(line['points'][1]-line['points'][0])>=min(h,w)*.3
           and np.linalg.norm(line['points'].mean(axis=0)-center)<min(h,w)*.33
           and .1<abs(line['unit'][0])<.7 and abs(line['unit'][1])>.6]
    assert {int(np.sign(line['unit'][0]*line['unit'][1])) for line in inner}=={-1,1}
    candidate=source.copy();mask=np.zeros((h,w),dtype='uint8')
    for line in inner:
        a,b=line['points']
        start=np.rint(a+.15*(b-a)).astype(int);end=np.rint(a+.85*(b-a)).astype(int)
        cv2.line(mask,tuple(start),tuple(end),1,max(3,round(min(h,w)*.1)))
    backing=np.median(source[int(h*.3):int(h*.7),int(w*.4):int(w*.6)].reshape(-1,3),axis=0)
    candidate[mask.astype(bool)]=backing
    assert evidence.measure(source)['passed']
    assert not evidence.measure(candidate)['passed']


def test_model_selection_cannot_publish_a_draft_that_loses_a_supported_line(monkeypatch):
    from copy import deepcopy
    from src.iCCModules import imageCompositeConverterModelSelection as selection
    old=dict(normalized_mse=.01,foreground_mse=.02,foreground_iou=.7,edge_alignment=.7,passed=False,
             line_structure=dict(loss=.775,violation=.5,lines=[
                 dict(points=[[0,0],[10,10]],loss=.1,reliable=True),
                 dict(points=[[20,0],[30,10]],loss=1.,reliable=True)]))
    new=deepcopy(old)
    new.update(normalized_mse=.001,foreground_mse=.002,foreground_iou=.95,edge_alignment=.95)
    new['line_structure']['lines'][0]['loss']=1.
    new['line_structure']['lines'][1]['loss']=0.
    svg='<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" data-case="first"><line x1="2" y1="4" x2="12" y2="4" stroke="gray"/><line x1="2" y1="20" x2="12" y2="20" stroke="gray"/></svg>'
    monkeypatch.setattr(selection,'vector_candidate_quality',lambda image,pixels,content:deepcopy(old if 'data-case="first"' in content else new))
    image=np.zeros((40,40,3),dtype='uint8')
    chooser=selection.ModelSelection(image,'Zwei Linien.',lambda *args:image)
    chooser.consider('first',dict(svg=svg))
    chooser.consider('later',dict(svg=svg.replace('data-case="first"','data-case="later"')))
    assert chooser.best.model=='first'


def test_smoothing_jpeg_head_noise_preserves_geometry_but_removing_the_shaft_does_not():
    from pathlib import Path
    source=cv2.imread(str(Path(__file__).resolve().parents[1]/'artifacts/images_to_convert/GE9011_6M.jpg'))
    height,width=source.shape[:2]
    mask=np.zeros((height,width),dtype='uint8')
    cv2.fillPoly(mask,[np.array([[width//2,0],[0,width],[width,width]])],1)
    mask=cv2.erode(mask,np.ones((3,3),dtype='uint8')).astype(bool)
    cleaned=source.copy()
    cleaned[mask]=np.median(source[mask],axis=0)
    evidence=lines.LineEvidence(source)
    assert evidence.measure(cleaned)['passed']
    cleaned[width+2:,width//4:3*width//4]=255
    assert not evidence.measure(cleaned)['passed']


def test_affine_color_channels_share_geometry_detection_without_losing_stroke_protection(monkeypatch):
    original = lines._detect
    calls = []
    def detect(channel):
        calls.append(channel.copy())
        return original(channel)
    monkeypatch.setattr(lines,'_detect',detect)
    source = np.full((32,40,3),230,dtype='uint8')
    source[15:17,4:36] = (100,140,180)
    evidence = lines.LineEvidence(source)
    assert len(calls)==1
    assert int(np.ptp(calls[0]))==130
    assert evidence.measure(source)['passed']
    assert evidence.measure(source)['supported']
    assert not evidence.measure(np.full_like(source,230))['passed']



def _measurement_cache_case(monkeypatch):
    monkeypatch.setattr(lines, '_detect', lambda gray: np.array([[[4, 16], [35, 16]]], dtype=float))
    image = np.full((32, 40, 3), 230, dtype='uint8')
    cv2.line(image, (4, 16), (35, 16), (90, 90, 90), 2, cv2.LINE_AA)
    return lines.LineEvidence(image), image


def test_line_measurement_reuses_equal_float32_pixels(monkeypatch):
    evidence, image = _measurement_cache_case(monkeypatch)
    original = lines._profile
    calls = []
    def profile(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)
    monkeypatch.setattr(lines, '_profile', profile)
    expected = evidence.measure(image)
    first_calls = len(calls)
    assert first_calls and expected['passed']
    assert evidence.measure(image.astype('float32')) == expected
    assert len(calls) == first_calls


def test_line_measurement_rechecks_pixels_changed_in_place(monkeypatch):
    evidence, image = _measurement_cache_case(monkeypatch)
    candidate = image.copy()
    assert evidence.measure(candidate)['passed']
    candidate[:] = 230
    erased = evidence.measure(candidate)
    assert not erased['passed'] and erased['violation'] > 0
    candidate[:] = image
    assert evidence.measure(candidate)['passed']


def test_line_measurement_returns_independent_cached_reports(monkeypatch):
    from copy import deepcopy
    evidence, image = _measurement_cache_case(monkeypatch)
    report = evidence.measure(image)
    expected = deepcopy(report)
    report['loss'] = 99
    report['lines'][0]['loss'] = 99
    report['lines'][0]['points'][0][0] = 999
    assert evidence.measure(image) == expected
