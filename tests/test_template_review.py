"""Prepared manual checks; importing these does not start a conversion."""
import numpy as np
from src.imageConverterTemplateReview import difference_images


def test_diff_distinguishes_missing_and_extra_ink_without_unsigned_wrap():
    original = np.array([[[0,0,0],[255,255,255],[100,120,140]]],dtype=np.uint8)
    rendered = np.array([[[255,255,255],[0,0,0],[100,120,140]]],dtype=np.uint8)
    heat, signed = difference_images(original,rendered)
    assert heat[0,0].tolist()==[255,0,0]
    assert heat[0,1].tolist()==[255,0,0]
    assert signed[0,0].tolist()==[0,0,255]
    assert signed[0,1].tolist()==[255,0,0]
    assert signed[0,2].tolist()==[255,255,255]


def test_identical_pixels_have_a_white_diff():
    original = np.full((7,9,3),123,dtype=np.uint8)
    heat,signed = difference_images(original,original)
    assert np.all(heat==255) and np.all(signed==255)


def test_missing_independent_renderer_blocks_approval_and_preserves_template(tmp_path,monkeypatch):
    from PIL import Image
    from src.imageConverterTemplateReview import review_template
    from src.iCCModules import imageCompositeConverterRendering as rendering
    from src.iCCModules import imageCompositeConverterSvgComponents as components
    target = np.full((32,32,3),255,dtype=np.uint8)
    target[8:24,8:24]=100
    source = tmp_path/'original.png'; Image.fromarray(target).save(source)
    sample = tmp_path/'sample.svg'
    sample.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32"><rect x="8" y="8" width="16" height="16" fill="#646464"/></svg>')
    before = sample.read_bytes()
    monkeypatch.setattr(rendering,'render_svg_to_numpy_inprocess',lambda *a,**k:target.copy())
    def unavailable(*args):
        raise ValueError('independent renderer unavailable')
    monkeypatch.setattr(components,'_render_rgba_pixels',unavailable)
    report = review_template(source,sample,tmp_path/'review','Ein Quadrat.')
    assert report['status']=='blocked' and not report['passed']
    assert report['independent'] is None and report['renderer_error']
    assert sample.read_bytes()==before
    assert all((tmp_path/'review'/(name+'.png')).is_file() for name in ['original','rendered','difference','ink'])
