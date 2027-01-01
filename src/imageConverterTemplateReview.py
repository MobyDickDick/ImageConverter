"""On-demand review of an unchanged SVG; never starts an optimization."""
from pathlib import Path
import hashlib
import subprocess
import numpy as np
from PIL import Image


def difference_images(target, rendered):
    """Absolute RGB error and signed ink error at the original resolution."""
    delta = np.abs(target.astype(float)-rendered.astype(float)).max(axis=2)
    heat = np.full_like(target,255)
    heat[:,:,1] = heat[:,:,2] = 255-np.minimum(255,delta*4).astype('uint8')
    signed = np.full_like(target,255)
    ink = rendered.astype(float).mean(axis=2)-target.astype(float).mean(axis=2)
    strength = np.minimum(255,abs(ink)*4).astype('uint8')
    missing, extra = ink>0, ink<0
    signed[missing,0] -= strength[missing]; signed[missing,1] -= strength[missing]
    signed[extra,1] -= strength[extra]; signed[extra,2] -= strength[extra]
    return heat,signed


def review_template(source, sample, output, description):
    import cv2
    import fitz
    from src.imageConverterSample import prepare_sample
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    from src.iCCModules.imageCompositeConverterSvgComponents import _render_rgba_pixels
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
    from src.imageConverterCatalog import atomic_json
    with Image.open(source) as image:
        target = np.asarray(image.convert('RGB'))
    h,w = target.shape[:2]
    data = Path(sample).read_bytes()
    svg = prepare_sample(data,w,h)
    primary = render_svg_to_numpy_inprocess(svg,w,h,fitz_module=fitz,np_module=np,cv2_module=cv2)
    if primary is None:
        raise ValueError('Die Vorlage konnte nicht gerendert werden.')
    primary = primary[:,:,::-1].copy()
    independent, renderer_error = None,''
    try:
        rgba = Image.fromarray(_render_rgba_pixels(svg,w,h),'RGBA')
        white = Image.new('RGBA',rgba.size,'white'); white.alpha_composite(rgba)
        independent = np.asarray(white.convert('RGB'))
    except (OSError,ValueError,TypeError,subprocess.SubprocessError) as exc:
        renderer_error = str(exc)
    description_error = ''
    try:
        validate_svg_assertions(svg,description_assertions(description))
    except ValueError as exc:
        description_error = str(exc)
    quality = pixel_quality(target,primary)
    other = pixel_quality(target,independent) if independent is not None else None
    passed = bool(quality['passed'] and other and other['passed'] and description.strip() and not description_error)
    output = Path(output); output.mkdir(parents=True,exist_ok=True)
    display = independent if independent is not None else primary
    heat,signed = difference_images(target,display)
    for name,pixels in [('original',target),('rendered',display),('difference',heat),('ink',signed)]:
        Image.fromarray(pixels).save(output/(name+'.png'))
    report = dict(passed=passed,status='passed' if passed else 'blocked' if other is None else 'needs_work',
        primary=quality,independent=other,renderer_error=renderer_error,
        description_error=description_error,description=description,
        source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest(),
        svg_sha256=hashlib.sha256(data).hexdigest(),width=w,height=h,
        message='Vorlage besteht Bildvergleich und Beschreibungsprüfung.' if passed else
            'Prüfung unvollständig: unabhängiger Renderer fehlt.' if other is None else
            'Vorlage noch nicht in Ordnung: Bildvergleich oder Beschreibungsprüfung offen.')
    from src.imageConverterDescriptionCheck import check_description
    description_check = check_description(Image.fromarray(target), description)
    report['description_check'] = description_check
    if description_check['status'] == 'mismatch':
        report['message'] = description_check['message'] + ' Bitte die Beschreibung prüfen und korrigieren.'
        report['passed'] = False
        report['status'] = 'needs_work'
    atomic_json(output/'report.json',report)
    return report
