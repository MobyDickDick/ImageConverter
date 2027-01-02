"""Fit only the circle and mirrored pair of lines declared by the description."""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality, vector_quality_score
from src.iCCModules.imageCompositeConverterFilledSymbols import _hex, _image, _register


def symmetric_circle_lines_spec(description):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    text = ' '.join(normalize_description(description).casefold().split())
    # A bounded three-object construction, independent of catalogue names.
    # Consume every clause: extra objects and negated contacts must not acquire
    # a false complete contract just because a circle/line phrase was found.
    converging = re.fullmatch(
        r'(?:ein )?kreis mit (?:einem )?(?:grauem|dunkelgrauem|hellgrauem) rand und '
        r'zwei (?:dunkelgrauen|grauen|schwarzen) linien, deren enden den kreisrand berühren[.;] '
        r'die linien laufen (?:gegen|nach) (?P<near>oben|unten|links|rechts) aufeinander zu[.;] '
        r'die form ist symmetrisch (?:in bezug auf|bezüglich) eine[r]? '
        r'(?P<axis>vertikale|vertikalen|senkrechte|senkrechten|horizontale|horizontalen|waagerechte|waagerechten) '
        r'symmetrieachse[.;]?', text)
    if converging:
        horizontal = converging['axis'].startswith(('horizontal', 'waagerecht'))
        if converging['near'] not in (('links', 'rechts') if horizontal else ('oben', 'unten')):
            return None
        return dict(axis='horizontal' if horizontal else 'vertical',
                    touches_rim=True, narrower=converging['near'])
    # The foreground rim is the same circle's outline, not a second object.
    # Consume the complete layered construction, including repeated references
    # to the same pair. Unknown additions must still leave this model closed.
    rim_pair = re.fullmatch(
        r'grauer kreis mit (?P<fill>rotem|grünem|blauem|grauem|gelbem) hintergrund[.;]+ '
        r'es gibt zwei (?P<ink>weissen|weißen|schwarzen|dunkelgrauen) strecken, '
        r'welche von rand bis zum rand gezeichnet sind[.;]+ '
        r'die form ist symmetrisch bezüglich einer '
        r'(?P<axis>vertikalen|horizontalen) (?:symmetrischen )?symmetrieachse[.;]+ '
        r'zuforderst ist noch einmal ein grauer kreisrand gezeichnet[.;]*', text)
    if rim_pair:
        return dict(axis='horizontal' if rim_pair['axis'] == 'horizontalen' else 'vertical',
                    light_lines=rim_pair['ink'] in {'weissen', 'weißen'}, touches_rim=True,
                    paint_contract=dict(fill=rim_pair['fill'][:-1]+'n',
                                        ink=rim_pair['ink'][:-1], rim='gray'))
    layered = re.fullmatch(
        r'zuhinterst ist ein kreis mit einem grauen rand und einem '
        r'(?P<fill>roten|grünen|blauen|grauen|gelben) hintergrund[.;]+ '
        r'bezüglich der (?P<axis>vertikalen|senkrechten|horizontalen|waagerechten) '
        r'symmetrieachse sind zwei gleich lange (?P<ink>weisse|weiße|schwarze|dunkelgraue) '
        r'(?:striche|linien) gezeichnet[.;]+ '
        r'zuforderst ist ein (?:grauer|gauer) kreisrand, welcher gleich (?:gross|groß) und am gleichen ort '
        r'wie der kreisrand des (?P=fill) kreises zuhinterst ist[.;]+ '
        r'die enden der zwei (?P=ink)[n]? linien (?:verschwinden|verschwindaben) hinter dem grauen '
        r'kreisrand, berühren den grauen kreisrand aber[.;]+ '
        r'die (?:enden|endern) der (?P=ink)[n]? linien werden am kreisrand '
        r'(?:abgeschnitten|abgeschitten)[.;]*', text)
    if layered:
        return dict(axis='horizontal' if layered['axis'] in {'horizontalen', 'waagerechten'} else 'vertical',
                    light_lines=layered['ink'] in {'weisse', 'weiße'}, touches_rim=True,
                    paint_contract=dict(fill=layered['fill'], ink=layered['ink'], rim='gray'))
    match = re.fullmatch(
        r'(?:es ist ein |ein )grauer kreis mit grauem rand[.;] '
        r'im kreis sind zwei dunkelgraue linien enthalten, '
        r'(?:welche|welches|die) symmetrisch in bezug auf die '
        r'(?P<axis>horizontale|waagerechte|vertikale|senkrechte) symmetrieachse des kreises sind[.;]?'
        r'(?: die geraden linien berühren den kreis[.;]'
        r'(?: die (?P<side>linke|rechte) linie geht von unten links nach oben rechts[.;]?)?)?', text)
    if match:
        spec = dict(axis='horizontal' if match['axis'] in {'horizontale', 'waagerechte'} else 'vertical')
        if 'berühren den kreis' in text:
            spec['touches_rim'] = True
        if match['side']:
            if spec['axis'] != 'vertical':
                return None
            spec['narrower'] = 'oben' if match['side'] == 'linke' else 'unten'
        return spec
    # A circle's Hintergrundfarbe describes its interior, not the canvas.
    # Consume the whole description so additional objects/negations cannot
    # silently enter this closed, three-object model.
    match = re.fullmatch(
        r'(?:ein )?grauer kreis mit (?P<fill>roter|grüner|blauer|grauer|gelber) hintergrundfarbe[.;] '
        r'zwei (?P<ink>weisse|weiße|schwarze|dunkelgraue) linien, (?:welche|die) den rand des kreises berühren[.;] '
        r'die form ist symmetrisch in bezug auf eine (?P<axis>horizontale|waagerechte|vertikale|senkrechte) '
        r'linie durch die mitte des kreises[.;]?', text)
    if match:
        return dict(axis='horizontal' if match['axis'] in {'horizontale', 'waagerechte'} else 'vertical',
                    light_lines=match['ink'] in {'weisse', 'weiße'}, touches_rim=True,
                    paint_contract=dict(fill=match['fill'][:-1]+'n', ink=match['ink'], rim='gray'))
    match = re.fullmatch(
        r'grauer kreis und hellgraue kreisfläche[.;] weiter: zwei graue linien, '
        r'(?:welche|die) den rand berühren[.;] die grauen linien sind symmetrisch zur '
        r'(?P<axis>horizontalen|vertikalen) symmetrielinie des kreises[.;] '
        r'die abstände der beiden linien sind (?P<near>links|rechts|oben|unten) kleiner als '
        r'(?P<far>links|rechts|oben|unten)[.;]?', text)
    if match:
        horizontal = match['axis'] == 'horizontalen'
        sides = ('links', 'rechts') if horizontal else ('oben', 'unten')
        if (match['near'], match['far']) not in (sides, sides[::-1]):
            return None
        return dict(axis='horizontal' if horizontal else 'vertical', touches_rim=True,
                    narrower=match['near'])
    return None


def _project_paint(fill, rim, ink, spec):
    """Keep declared paint families while allowing shade refinement (RGB 0..1)."""
    fill, rim, ink = (np.asarray(value, dtype=float).copy() for value in (fill, rim, ink))
    if spec.get('light_lines'):
        ink[:] = np.clip(ink.mean(), 235/255, 1.)
    contract = spec.get('paint_contract')
    if contract:
        rim[:] = np.clip(rim.mean(), .15, .85)
        if contract['ink'] not in {'weisse', 'weiße'}:
            ink[:] = np.clip(ink.mean(), 0., .35)
        channel = {'roten': 0, 'grünen': 1, 'blauen': 2}.get(contract['fill'])
        if channel is not None:
            others = [i for i in range(3) if i != channel]
            fill[others] = np.clip(fill[others], 0., .75)
            fill[channel] = np.clip(fill[channel], max(.4, float(fill[others].max())+.15), 1.)
        elif contract['fill'] == 'grauen':
            fill[:] = fill.mean()
        else:  # yellow
            fill[2] = np.clip(fill[2], 0., .6)
            fill[:2] = np.clip(fill[:2], max(.6, float(fill[2])+.15), 1.)
    return fill, rim, ink


def validate_symmetric_circle_lines(svg, spec):
    """Check the same relations after template transforms and later refinement."""
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    from src.iCCModules.imageCompositeConverterRepresentation import EXCLUDED
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    circles, lines = [], []

    paints = []
    def visit(node, parent=(1., 0., 0., 1., 0., 0.), inherited=None):
        kind = node.tag.rsplit('}', 1)[-1]
        if kind in EXCLUDED:
            return
        style = dict(inherited or {'fill': 'black', 'stroke': 'none', 'opacity': '1',
                                   'stroke-opacity': '1', 'fill-opacity': '1',
                                   'display': 'inline', 'visibility': 'visible'})
        for key in style:
            if node.get(key) is not None:
                style[key] = node.get(key)
        if (inherited or {}).get('display') == 'none':
            style['display'] = 'none'
        # Opacity on a group multiplies, rather than replacing, child opacity.
        style['opacity'] = str(float((inherited or {}).get('opacity', '1'))*float(node.get('opacity', '1')))
        matrix = _compose(parent, _transform(node.get('transform', '')))
        a, b, c, d, tx, ty = matrix
        def mapped(points):
            return np.asarray(points) @ np.array([[a, b], [c, d]]) + [tx, ty]
        if kind == 'circle':
            sx, sy = np.hypot(a, b), np.hypot(c, d)
            if not np.isclose(sx, sy) or not np.isclose(a*c+b*d, 0.):
                raise ValueError('symmetric_circle_lines:deformed_circle')
            circles.append((mapped([[float(node.get('cx', '0')), float(node.get('cy', '0'))]])[0],
                            float(node.get('r', '0'))*sx, float(node.get('stroke-width', '1'))*sx))
        elif kind == 'line':
            lines.append(mapped([[float(node.get('x1', '0')), float(node.get('y1', '0'))],
                                 [float(node.get('x2', '0')), float(node.get('y2', '0'))]]))
        if kind in {'circle', 'line'}:
            paints.append((kind, style, float(node.get('stroke-width', '1'))))
        for child in node:
            visit(child, matrix, style)
    visit(ET.fromstring(inline_simple_svg_styles(svg)))
    if len(circles) != 1 or len(lines) != 2:
        raise ValueError('symmetric_circle_lines:incomplete')
    if spec.get('light_lines') or spec.get('paint_contract'):
        from PIL import ImageColor
        def rgb(value):
            try:
                color = np.asarray(ImageColor.getrgb(value), dtype=float)/255
                if color.shape != (3,):
                    raise ValueError('unsupported alpha color')
                return color
            except (ValueError, TypeError) as exc:
                raise ValueError('symmetric_circle_lines:unsupported_paint') from exc
        circle_style = next(style for kind, style, _ in paints if kind == 'circle')
        for kind, style, width in paints:
            if kind != 'line':
                continue
            fill, rim, ink = rgb(circle_style['fill']), rgb(circle_style['stroke']), rgb(style['stroke'])
            expected = _project_paint(fill, rim, ink, spec)
            actual = (fill, rim, ink) if spec.get('paint_contract') else (expected[0], expected[1], ink)
            if (not all(np.allclose(a, b, atol=1/255, rtol=0.) for a, b in zip(actual, expected))
                    or width <= 0 or float(style['opacity'])*float(style['stroke-opacity']) < .99
                    or style['display'] == 'none' or style['visibility'] != 'visible'
                    or (spec.get('paint_contract') and (float(circle_style['opacity']) < .99
                        or float(circle_style['stroke-opacity']) < .99 or float(circle_style['fill-opacity']) < .99
                        or circle_style['display'] == 'none' or circle_style['visibility'] != 'visible'
                        or circles[0][2] <= 0))):
                raise ValueError('symmetric_circle_lines:wrong_paint')
    center, radius, rim_width = circles[0]
    tolerance = max(1e-4, radius*1e-5)
    if radius <= 0 or any(np.linalg.norm(line[1]-line[0]) < tolerance
                          or np.max(np.linalg.norm(line-center, axis=1)) > radius+tolerance for line in lines):
        raise ValueError('symmetric_circle_lines:outside_circle')
    if spec.get('touches_rim') and any(
            not np.allclose(np.linalg.norm(line-center, axis=1), radius-rim_width/2,
                            atol=tolerance*2, rtol=0.) for line in lines):
        raise ValueError('symmetric_circle_lines:detached_from_rim')
    reflection = lines[0].copy()
    axis = 1 if spec['axis'] == 'horizontal' else 0
    reflection[:, axis] = 2*center[axis]-reflection[:, axis]
    if not any(np.allclose(reflection, other, atol=tolerance, rtol=0.) for other in (lines[1], lines[1][::-1])):
        raise ValueError('symmetric_circle_lines:wrong_symmetry')
    if any(np.allclose(lines[0], other, atol=tolerance, rtol=0.) for other in (lines[1], lines[1][::-1])):
        raise ValueError('symmetric_circle_lines:duplicate_line')
    if spec.get('narrower'):
        along = 1-axis
        ordered = lines[0][np.argsort(lines[0][:, along])]
        gaps = abs(ordered[:, axis]-center[axis])
        near = 0 if spec['narrower'] in {'links', 'oben'} else 1
        if gaps[near]+tolerance >= gaps[1-near] or np.prod(ordered[:, axis]-center[axis]) <= 0:
            raise ValueError('symmetric_circle_lines:wrong_gap_direction')


def constrain_circle_lines(shapes, spec):
    """Project independent proposals onto the declared geometric relations.

    One circle and one infinite line remain variable. The rim intersections
    and reflected second chord are derived, so every paint/pose mutation can
    be compared without first breaking the description.
    """
    circle = next(s for s in shapes.values() if s['kind']=='circle')
    lines = [s for key,s in sorted(shapes.items()) if s['kind']=='line']
    center = circle['center']; radius = circle['size'][0]/2
    circle['stroke'] = min(circle['stroke'],radius*.4)
    if spec.get('light_lines') or spec.get('paint_contract'):
        # Geometry projection must not mutate the caller's parameter history.
        circle['paint'] = circle['paint'].copy()
        lines[0]['paint'] = lines[0]['paint'].copy()
        fill, rim, ink = _project_paint(circle['paint'][:3], circle['paint'][3:6], lines[0]['paint'][3:6], spec)
        circle['paint'][:3], circle['paint'][3:6] = fill, rim
        circle['paint'][9] = .5
        lines[0]['paint'][3:6] = ink
    radius = max(1e-6, radius-circle['stroke']/2) if spec.get('touches_rim') else radius*.85
    axis = 1 if spec['axis']=='horizontal' else 0
    along = 1-axis
    first = lines[0]['points']-center
    direction = first[1]-first[0]
    direction /= max(1e-9, np.linalg.norm(direction))
    if np.linalg.norm(direction)<.5:
        direction = np.eye(2)[along]
    if direction[along]<0:
        direction = -direction
    # A chord perpendicular to the symmetry axis reflects onto itself.
    # Keep even degenerate/coincident proposals as two distinct chords.
    if abs(direction[along]) < .01:
        direction[along] = .01
        direction /= np.linalg.norm(direction)
    normal = np.array([-direction[1],direction[0]])
    offset = float(np.clip(first[0]@normal,-radius*.9,radius*.9))
    if abs(offset)<radius*.08:
        offset = radius*.08
    if spec.get('narrower'):
        # In axis coordinates, both endpoints stay on the same side and the
        # required opening direction is retained while slope/offset vary.
        offset = abs(offset)
        angle = np.clip(abs(np.arctan2(direction[axis],direction[along])), .01,
                        np.arcsin(offset/radius)*.95)
        sign = -1 if spec['narrower'] in {'links','oben'} else 1
        direction = np.zeros(2); direction[along] = np.cos(angle); direction[axis] = sign*np.sin(angle)
        normal = np.zeros(2); normal[along] = direction[axis]; normal[axis] = -direction[along]
    closest = offset*normal
    distance = np.sqrt(max(0.,radius**2-offset**2))
    points = np.array([closest-distance*direction,closest+distance*direction])+center
    second = points.copy(); second[:,axis] = 2*center[axis]-second[:,axis]
    for line, endpoints in zip(lines,(points,second)):
        line['points'] = endpoints
        line['center'] = endpoints.mean(axis=0)
        line['size'] = (2*distance, 2*distance)
        delta = endpoints[1]-endpoints[0]
        line['angle'] = float(np.arctan2(delta[1], delta[0]))
    lines[1]['stroke'] = lines[0]['stroke']
    lines[1]['paint'] = lines[0]['paint'].copy()


def fit_symmetric_circle_lines(width, height, *, description, image, render_fn, error_fn):
    spec = symmetric_circle_lines_spec(description)
    pixels = _image(width, height, image)
    if spec is None or pixels is None:
        return None
    gray = pixels.mean(axis=2)
    background = np.median(np.concatenate((pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1])), axis=0)
    mask = (np.max(abs(pixels-background), axis=2) > 18).astype('uint8')
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)[:, 0].astype(float)+.5
    if len(contour) < 16:
        return None
    coef = np.linalg.lstsq(np.c_[2*contour, np.ones(len(contour))], (contour**2).sum(axis=1), rcond=None)[0]
    center = coef[:2]
    outer = np.sqrt(max(0., coef[2]+center@center))
    if outer < 4 or np.mean(abs(np.linalg.norm(contour-center, axis=1)-outer)) > max(.8, outer*.06):
        return None
    yy, xx = np.indices(gray.shape, dtype=float)+.5
    radial = np.hypot(xx-center[0], yy-center[1])
    interior = radial < outer*.88
    fill = np.median(pixels[interior], axis=0)
    light_lines = spec.get('light_lines', False)
    marks = interior & ((gray > fill.mean()+25) if light_lines else (gray < fill.mean()-25))
    axis = 1 if spec['axis'] == 'horizontal' else 0
    marks &= (yy if axis else xx) < center[axis]-outer*.12
    y, x = np.nonzero(marks)
    if len(x) < 5:
        return None
    points = np.c_[x+.5, y+.5]
    vx, vy, px, py = cv2.fitLine(points.astype('float32'), cv2.DIST_HUBER, 0, .01, .01).ravel()
    direction = np.array([vx, vy], dtype=float)
    closest = np.array([px, py])-center
    closest -= (closest@direction)*direction
    radius = min(outer, center[0], width-center[0], center[1], height-center[1])-.5
    distance = np.sqrt(max(0., (radius-.5)**2-closest@closest))
    endpoints = np.array([closest-distance*direction, closest+distance*direction])+center
    rim = np.percentile(pixels[(radial > outer-1.5) & (radial < outer+.5)], 15, axis=0)
    if spec.get('touches_rim'):
        # Avoid seeding a gray rim with the colored interior or white canvas.
        neutral_rim = pixels[(radial > outer-1.5) & (radial < outer+.5)
                             & (np.ptp(pixels, axis=2) < 20) & (gray < 240)]
        if len(neutral_rim):
            rim = np.percentile(neutral_rim, 15, axis=0)
    ink = np.percentile(pixels[y, x], 85 if light_lines else 15, axis=0)
    if light_lines:
        # A subpixel white stroke may have no unblended source pixel. Its
        # declared white paint is a better seed than the pink/blue edge blend.
        ink = np.repeat(max(235., float(ink.max())), 3)
    # Circle, line widths and one free segment. Reflection defines the other;
    # neither pixels nor optimization can introduce additional objects.
    initial = np.r_[center, radius, 1., 1., (endpoints-center).ravel(), fill, rim.mean(), ink.mean()]

    def segment(p):
        first = p[5:9].reshape(2, 2)
        if not spec.get('touches_rim'):
            return first
        # Optimize one infinite line; both endpoints are derived from its
        # intersection with the inner rim. Contact survives every refinement.
        direction = first[1]-first[0]
        length = np.linalg.norm(direction)
        if length < 1e-9:
            return None
        direction = direction/length
        closest = first[0]-(first[0]@direction)*direction
        squared = (p[2]-p[3]/2)**2-closest@closest
        if squared <= 0:
            return None
        distance = np.sqrt(squared)
        return np.array([closest-distance*direction, closest+distance*direction])

    def build(p):
        cx, cy, radius, sw, lw = p[:5]
        first = segment(p)+[cx, cy]
        second = first.copy()
        second[:, axis] = 2*p[axis]-second[:, axis]
        fill = p[9:12]
        rim, ink = (np.repeat(shade, 3) for shade in p[12:])
        # Raster fitters use BGR; the shared paint contract uses RGB.
        fill, rim, ink = (value[::-1]*255 for value in
                          _project_paint(fill[::-1]/255, rim[::-1]/255, ink[::-1]/255, spec))
        cap = 'butt' if spec.get('touches_rim') else 'round'
        clip = ' clip-path="url(#chord_interior)"' if spec.get('paint_contract') else ''
        defs = (f'<defs><clipPath id="chord_interior"><circle cx="{cx:.5f}" cy="{cy:.5f}" '
                f'r="{radius-sw/2:.5f}"/></clipPath></defs>') if clip else ''
        lines = ''.join(f'<line x1="{a[0]:.5f}" y1="{a[1]:.5f}" x2="{b[0]:.5f}" y2="{b[1]:.5f}" '
                        f'stroke="{_hex(ink)}" stroke-width="{lw:.5f}" stroke-linecap="{cap}"{clip}/>'
                        for a, b in (first, second))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                f'{defs}<rect width="{width}" height="{height}" fill="{_hex(background)}"/>'
                f'<circle cx="{cx:.5f}" cy="{cy:.5f}" r="{radius:.5f}" '
                f'fill="{_hex(fill)}" stroke="{_hex(rim)}" stroke-width="{sw:.5f}"/>'+lines+'</svg>')

    def valid(p):
        cx, cy, radius, sw, lw = p[:5]
        first = segment(p)
        if first is not None and spec.get('narrower'):
            ordered = first[np.argsort(first[:,1-axis])]
            gaps = abs(ordered[:,axis])
            near = 0 if spec['narrower'] in {'links','oben'} else 1
            if gaps[near]+1e-4 >= gaps[1-near] or np.prod(ordered[:,axis]) <= 0:
                return False
        return (np.isfinite(p).all() and radius > 3 and .25 <= min(sw, lw) <= max(sw, lw) < radius*.4
                and first is not None
                and radius+sw/2 <= min(cx, width-cx, cy, height-cy)+1e-7
                and np.max(np.linalg.norm(first, axis=1)) <= radius
                and np.linalg.norm(first[1]-first[0]) > radius*.25
                and np.all((p[9:] >= 0) & (p[9:] <= 255)))

    result = _register(initial, 9, build, valid, image, render_fn, error_fn,
                       'description_symmetric_circle_lines_v1', allow_portfolio=False,
                       max_evaluations=1800, reconsider_after=0,
                       satisfactory_fn=lambda p, m: valid(p), seeded_order=False,
                       refinement_steps=(4., 2., 1., .5, .25, .125, .0625, .03125))
    if result is not None and not pixel_quality(image, result['rendered'])['passed']:
        def quality_loss(a, b):
            quality = pixel_quality(a, b)
            return (float(not quality['passed'])+1-quality['foreground_iou']
                    +.1*quality['normalized_mse']+.05*(1-quality['edge_alignment']))
        refined = _register(result['parameters'], 9, build, valid, image, render_fn, error_fn,
                            'description_symmetric_circle_lines_quality', allow_portfolio=False,
                            max_evaluations=900, reconsider_after=0, loss_fn=quality_loss,
                            satisfactory_fn=lambda p, m: valid(p), seeded_order=False,
                            initial_error_bound=result['initial_error'],
                            refinement_steps=(.5, .25, .125, .0625, .03125))
        if refined is not None:
            total_evaluations = result['evaluations']+refined['evaluations']
            before, after = pixel_quality(image, result['rendered']), pixel_quality(image, refined['rendered'])
            if (not after['passed'], vector_quality_score(after)) < (not before['passed'], vector_quality_score(before)):
                result = refined
            result['evaluations'] = total_evaluations
    if result is not None:
        validate_symmetric_circle_lines(result['svg'], spec)
        result['quality'] = pixel_quality(image, result['rendered'])
    return result
