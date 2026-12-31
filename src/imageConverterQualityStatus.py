"""Export evidence policy shared by the GUI and saved diagnostics."""
import hashlib


def renderer_status(renderers):
    states = []
    for name in ('mupdf', 'librsvg'):
        result = renderers.get(name) or {}
        states.append('unverified' if 'error' in result or
                      not isinstance(result.get('satisfactory'), bool) else
                      'passed' if result['satisfactory'] else 'failed')
    if 'failed' in states:
        return 'failed'
    return 'unverified' if 'unverified' in states else 'passed'


def export_evidence(source, svg, description, *, original_text=None, references=()):
    """Use the existing diagnostic gates, without a second quality checker."""
    import cv2
    from tools.run_plan_b_variations import measure_quality, render
    from tools.evaluate_svg_text_baseline import render_librsvg
    content = svg.read_bytes()
    image = cv2.imread(str(source))
    measurements = {}
    for name, renderer in (('mupdf', render), ('librsvg', render_librsvg)):
        try:
            measurements[name] = measure_quality(image, content.decode('utf-8-sig'),
                render_fn=renderer, description=description)
        except Exception as exc:
            measurements[name] = dict(error=str(exc))
    from src.imageConverterDescriptionContract import description_contract
    from PIL import Image
    try:
        with Image.open(source) as original_image:
            contract = description_contract(description, content.decode('utf-8-sig'),
                original_text=original_text, references=references, source='description_argument', image=original_image)
    except OSError:
        contract = description_contract(description, content.decode('utf-8-sig'),
            original_text=original_text, references=references, source='description_argument')
    pixel_status = renderer_status(measurements)
    return dict(description_contract=contract, pixel_status=pixel_status, svg_sha256=hashlib.sha256(content).hexdigest(),
                renderers=measurements, status=(pixel_status if pixel_status != 'passed' or contract['overall_approval'] else 'draft'),
                runtime_description_scope='supported assertions only',
                independent_semantic_status='unverified')
