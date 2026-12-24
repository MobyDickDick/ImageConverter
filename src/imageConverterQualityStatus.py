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


def export_evidence(source, svg, description):
    """Use the existing diagnostic gates, without a second quality checker."""
    import cv2
    from pathlib import Path
    from src.iCCModules.imageCompositeConverterDescriptions import loadCatalogDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_similarity_description
    from tools.run_plan_b_variations import measure_quality, render
    from tools.evaluate_svg_text_baseline import render_librsvg
    content = svg.read_bytes()
    image = cv2.imread(str(source))
    try:
        resolved = resolve_similarity_description(
            description,
            loadCatalogDescriptionMappingImpl(Path(__file__).resolve().parents[1]),
        ).text
    except Exception:
        resolved = description
    measurements = {}
    for name, renderer in (('mupdf', render), ('librsvg', render_librsvg)):
        try:
            measurements[name] = measure_quality(image, content.decode('utf-8-sig'),
                render_fn=renderer, description=resolved)
        except Exception as exc:
            measurements[name] = dict(error=str(exc))
    return dict(svg_sha256=hashlib.sha256(content).hexdigest(),
                renderers=measurements, status=renderer_status(measurements),
                runtime_description_scope='supported assertions only',
                independent_semantic_status='unverified')
