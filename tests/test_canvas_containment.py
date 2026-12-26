"""Contain actual painted geometry, rather than hiding overflow in raster crops."""
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
import pytest

from src.iCCModules.imageCompositeConverterCanvas import contain_svg, painted_bounds, within_canvas
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.imageConverterSample import render_svg


PUMP = ('<svg xmlns="http://www.w3.org/2000/svg" width="31" height="31" viewBox="0 0 31 31">'
        '<ellipse id="pump_circle" cx="15.784" cy="15.061" rx="14.873" ry="14.873" '
        'fill="#4fab61" stroke="#719675" stroke-width="0.892"/>'
        '<polygon id="pump_triangle" points="26.5,6.5 15.5,29.5 4.5,7.5" fill="#e0e8e1"/></svg>')


def scene(body, width=31, height=31, extra=''):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" {extra}>{body}</svg>'


def test_reported_pump_stroke_is_fitted_inside_original_canvas_without_cutting():
    assert not within_canvas(PUMP)
    result = contain_svg(PUMP)
    root = ET.fromstring(result)
    assert (root.get('width'), root.get('height'), root.get('viewBox')) == ('31', '31', '0 0 31 31')
    group = root.find('{*}g')
    values = group.get('transform').removeprefix('matrix(').removesuffix(')').split()
    sx, _, _, sy, tx, ty = map(float, values)
    assert sx == sy and 0 < sx <= 1
    circle = root.find('.//{*}ellipse')
    # Independent analytic bounds include half the stroke, not just the circle.
    cx, cy, radius, stroke = [float(circle.get(k)) for k in ('cx', 'cy', 'rx', 'stroke-width')]
    assert 0 <= sx*(cx-radius-stroke/2)+tx < sx*(cx+radius+stroke/2)+tx <= 31
    assert 0 <= sy*(cy-radius-stroke/2)+ty < sy*(cy+radius+stroke/2)+ty <= 31
    assert [node.get('id') for node in root.iter() if node.get('id')] == ['pump_circle', 'pump_triangle']
    validate_svg_assertions(result, description_assertions('Ein Kreis und ein Dreieck.'))
    assert within_canvas(result) and contain_svg(result) == result


def test_containment_preserves_the_colored_canvas_backing():
    original = scene('<rect width="31" height="31" fill="#d0d0d0"/>'
                     '<circle cx="15" cy="15" r="16" fill="green"/>')
    bounded = contain_svg(original)
    root = ET.fromstring(bounded)
    assert root[0].tag.rsplit('}', 1)[-1] == 'rect'
    assert root[0].get('width') == root[0].get('height') == '31'
    assert root.find('{*}g/{*}circle') is not None
    assert within_canvas(bounded)
    validate_svg_assertions(bounded, description_assertions('Ein Kreis auf grauem Hintergrund.'))


def test_search_renderer_does_not_move_off_canvas_shapes_into_the_viewport():
    import cv2
    import fitz
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    svg = scene('<rect x="-20" y="4" width="5" height="5" fill="black"/>')
    native = render_svg_to_numpy_inprocess(svg, 31, 31, fitz_module=fitz, np_module=np, cv2_module=cv2)
    assert native is not None and native.min() == 255
    bounded = render_svg_to_numpy_inprocess(contain_svg(svg), 31, 31,
        fitz_module=fitz, np_module=np, cv2_module=cv2)
    assert bounded is not None and bounded.min() == 0


def test_exact_observed_viewport_bounds_need_no_external_clip_measurement(monkeypatch):
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    cropped = canvas.observed_viewport_crop(scene('<rect x="-3" y="4" width="10" height="8"/>'),31,31)
    monkeypatch.setattr(canvas.shutil,'which',lambda *_:pytest.fail('redundant external clip measurement'))
    assert painted_bounds(cropped) == (0.,4.,7.,12.)
    assert within_canvas(cropped)
    assert ET.fromstring(contain_svg(cropped)).find('{*}rect').get('x') == '-3'


def test_proven_viewport_containment_needs_no_paint_measurement(monkeypatch):
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    cropped=canvas.observed_viewport_crop(scene('<rect x="-4" y="6" width="11" height="9"/>'),31,31)
    monkeypatch.setattr(canvas,'painted_bounds',lambda *a:pytest.fail('root clip already proves containment'))
    assert within_canvas(cropped)
    assert ET.fromstring(contain_svg(cropped)).find('{*}rect').get('x')=='-4'


@pytest.mark.parametrize('damage',['smaller_clip','duplicate_id','css_override','root_transform'])
def test_unproved_viewport_clips_still_use_the_full_bounds_measurement(monkeypatch,damage):
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    root = ET.fromstring(canvas.observed_viewport_crop(scene('<circle cx="0" cy="5" r="3"/>'),31,31))
    if damage=='smaller_clip':
        root.find('.//{*}clipPath/{*}rect').set('width','30')
    elif damage=='duplicate_id':
        root.find('{*}circle').set('id','observed_canvas_crop')
    elif damage=='css_override':
        root.set('style','clip-path:none')
    else:
        root.set('transform','translate(2 0)')
    measured=[]
    def measure(node,width,height):
        measured.append(node.get('clip-path'))
        return (-3.,2.,3.,8.)
    monkeypatch.setattr(canvas,'_measure',measure)
    svg=ET.tostring(root,encoding='unicode')
    assert painted_bounds(svg) == (-3.,2.,3.,8.)
    assert not within_canvas(svg)
    assert set(measured) == {'url(#observed_canvas_crop)'}


@pytest.mark.parametrize('body', [
    '<circle cx="15" cy="15" r="16" fill="green" stroke="gray" stroke-width="2"/>',
    '<g transform="translate(-8 12) rotate(25)"><rect width="40" height="12" stroke="black" stroke-width="4"/></g>',
    '<path d="M-10 -5 C-30 60 70 -30 40 45" fill="none" stroke="black" stroke-width="3"/>',
    '<line x1="-20" y1="-20" x2="40" y2="40" stroke="blue" stroke-width="5" stroke-linecap="round"/>',
    '<text x="-5" y="36" font-size="18">Motor</text>',
    '<rect x="-10" y="-10" width="50" height="50" fill="white"/>',
])
def test_fills_curves_text_transforms_and_strokes_are_contained(body):
    original = scene(body)
    assert not within_canvas(original)
    bounded = contain_svg(original)
    assert within_canvas(bounded), painted_bounds(bounded)
    assert contain_svg(bounded) == bounded
    assert ET.fromstring(bounded).get('width') == '31'


@pytest.mark.parametrize('aspect', ['none', 'xMidYMid meet', 'xMaxYMin slice'])
def test_nonzero_viewbox_and_aspect_ratio_mapping(aspect):
    original = scene('<circle cx="8" cy="22" r="20" stroke="black" stroke-width="2"/>',
                     width=60, height=31, extra=f'viewBox="10 20 80 60" preserveAspectRatio="{aspect}"')
    bounded = contain_svg(original, 60, 31)
    assert within_canvas(bounded, 60, 31), painted_bounds(bounded, 60, 31)
    assert ET.fromstring(bounded).get('viewBox') == '10 20 80 60'


def test_in_bounds_content_is_unchanged_and_deliberate_clipping_is_preserved():
    original = scene('<circle cx="15" cy="15" r="10"/>')
    bounded = ET.fromstring(contain_svg(original))
    assert bounded.get('overflow') == 'hidden'
    assert list(bounded)[0].attrib == list(ET.fromstring(original))[0].attrib
    from tools.evaluate_svg_text_baseline import find_librsvg
    try:
        find_librsvg()
    except FileNotFoundError:
        pytest.skip('independent SVG clip renderer not installed')
    clipped = scene('<defs><clipPath id="crop"><rect width="31" height="31"/></clipPath></defs>'
                    '<g clip-path="url(#crop)"><line x1="-100" y1="15" x2="200" y2="15" '
                    'stroke="red" stroke-width="2"/></g>')
    assert within_canvas(clipped) and within_canvas(contain_svg(clipped))
    assert ET.fromstring(contain_svg(clipped)).find('{*}g').get('transform') is None


@pytest.mark.parametrize('size', [230, 410, 600])
def test_exact_canvas_background_and_flat_band_caps_are_not_shrunk(size):
    # Conservative display-list bounds reserve a large measurement viewport
    # for thick joins. Fractional raster zoom used to invent outside ink even
    # though all horizontal butt caps and the backing end exactly at the edge.
    original = scene(f'<rect width="{size}" height="{size}" fill="white"/>'
        f'<polyline points="0,20 20,20 {size-20},{size-20} {size},{size-20}" '
        'fill="none" stroke="#e6e6e6" stroke-width="20"/>', width=size,height=size)
    assert painted_bounds(original)==(0.,0.,float(size),float(size))
    assert within_canvas(original)
    bounded=ET.fromstring(contain_svg(original))
    assert bounded.find('{*}g') is None
    assert len(list(bounded))==2


def test_preview_journal_and_saved_artifacts_use_the_bounded_vector(tmp_path):
    from src.imageConverterPreview import PreviewPublisher, AttemptJournal
    from src.iCCModules.imageCompositeConverterIterationArtifacts import writeAttemptArtifactsImpl
    import cv2
    pixels = render_svg(PUMP, 31, 31)
    source, output = tmp_path/'source.png', tmp_path/'preview.svg'
    Image.fromarray(pixels).save(source)
    publisher = PreviewPublisher(source, output, description='Ein Kreis und ein Dreieck.')
    try:
        publisher.consider(PUMP, pixels, bgr=False)
        assert within_canvas(output.read_text())
        assert within_canvas(AttemptJournal(tmp_path).read(1)['svg'])
    finally:
        publisher.close()
    writeAttemptArtifactsImpl(svg_out_dir=str(tmp_path), diff_out_dir=str(tmp_path),
        base_name='result', svg_content=PUMP, target_img=pixels[:, :, ::-1],
        render_svg_to_numpy_fn=lambda svg: render_svg(svg, 31, 31)[:, :, ::-1],
        create_diff_image_fn=lambda a,b: cv2.absdiff(a,b), cv2_module=cv2, create_commented_diff=False)
    saved = (tmp_path/'result.svg').read_text()
    assert within_canvas(saved)
    np.testing.assert_array_equal(render_svg(saved, 31, 31), pixels)


def test_supersampling_keeps_the_original_svg_canvas():
    import fitz
    bounded = contain_svg(PUMP)
    with fitz.open('svg', bounded.encode()) as doc:
        pix = doc[0].get_pixmap(matrix=fitz.Matrix(4, 4), alpha=False)
    expected = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)
    # The production renderer composites premultiplied alpha onto white;
    # MuPDF's opaque output rounds antialiasing values by up to one level.
    np.testing.assert_allclose(render_svg(PUMP, 124, 124), expected, atol=1, rtol=0)


def test_system_text_outside_the_viewport_is_contained_before_supersampling():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="31" height="31" viewBox="0 0 31 31">'
           '<text x="46" y="22" font-family="Arial" font-size="14" fill="#333333">R</text></svg>')
    boxes = []
    for size in (31,124):
        pixels = render_svg(svg,size,size)
        ys,xs = np.nonzero(np.min(pixels,axis=2)<210)
        assert len(xs)>size, 'The fitted label must remain visible at both resolutions'
        boxes.append(np.array([xs.min(),ys.min(),xs.max()+1,ys.max()+1])/size)
    np.testing.assert_allclose(boxes[0],boxes[1],atol=1/31,rtol=0)


def test_model_validation_binds_the_bounded_svg_not_the_overflowing_candidate():
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, svg_identity, raster_identity
    from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
    image = render_svg(PUMP, 31, 31)[:, :, ::-1].copy()
    session = ImageSearch(SearchPolicy())
    session.description_assertions = description_assertions('Ein Kreis und ein Dreieck.')
    session.bind_reference(image)
    result = dict(svg=PUMP, rendered=image)
    with image_search(session):
        assert validated_result(result, image)
    assert within_canvas(result['svg'])
    assert (svg_identity(result['svg']), raster_identity(image)) in session.validated
    assert (svg_identity(PUMP), raster_identity(image)) not in session.validated


def test_project_export_replaces_an_older_overflowing_result(tmp_path, monkeypatch):
    import io
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    try:
        buffer = io.BytesIO()
        Image.fromarray(render_svg(PUMP, 31, 31)).save(buffer, format='PNG')
        uploaded = jobs.upload('neutral.png', buffer.getvalue())
        job = jobs.jobs[uploaded['id']]
        job.update(status='done', result=True, quality='passed', description='Ein Kreis und ein Dreieck.')
        folder = jobs.folder(job['id'])
        (folder/'result.svg').write_text(contain_svg(PUMP))
        target = jobs.project_svg(job)
        target.parent.mkdir(parents=True)
        target.write_text(PUMP)
        old = gui.saved_svg_quality(folder/'source.png', target)
        assert not old['within_canvas'] and not old['passed']
        jobs.publish_best(job['id'])
        assert job['project_save']['status'] == 'saved'
        assert within_canvas(target.read_text())
        assert any(path.read_text() == PUMP for path in (jobs.project_directory/'gui_history').rglob('*.svg'))
    finally:
        jobs.close()


def test_observed_viewport_crop_keeps_native_geometry_and_actual_viewport_pixels():
    from src.iCCModules.imageCompositeConverterCanvas import observed_viewport_crop, without_redundant_viewport_crop
    original = scene('<rect x="-5" y="2" width="25" height="25" rx="4" fill="#335577"/>')
    cropped = observed_viewport_crop(original, 31, 31)
    assert ET.fromstring(cropped).find('{*}rect').attrib == ET.fromstring(original)[0].attrib
    assert ET.fromstring(without_redundant_viewport_crop(cropped)).get('clip-path') is None
    assert within_canvas(cropped)
    assert ET.fromstring(contain_svg(cropped)).find('{*}g') is None
    from tools.run_plan_b_variations import render as render_native_viewport
    np.testing.assert_array_equal(render_native_viewport(cropped, 31, 31), render_native_viewport(original, 31, 31))


def test_uniform_painted_border_is_source_evidence_of_a_native_crop():
    from src.iCCModules.imageCompositeConverterCanvas import contain_observed_svg
    from tools.run_plan_b_variations import render as render_native_viewport
    original=scene('<rect x="-.25" y="-.25" width="31.5" height="31.5" fill="#999999"/>')
    image=render_native_viewport(original,31,31)
    saved=contain_observed_svg(original,image)
    assert within_canvas(saved)
    assert ET.fromstring(saved).find('{*}rect').attrib==ET.fromstring(original)[0].attrib
    assert not any(node.get('transform') for node in ET.fromstring(saved).iter())
    np.testing.assert_array_equal(render_native_viewport(saved,31,31),image)
