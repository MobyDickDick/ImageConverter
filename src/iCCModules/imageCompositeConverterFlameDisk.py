"""Register nested upright flames: a polygonal crown and a cubic rounded bowl.

Raster boundaries initialize line regressions and bowl dimensions. The emitted
model has a bounded number of tongues, independent of raster resolution.
"""
from __future__ import annotations

from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description, gradient_direction

import re
import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterFilledSymbols import _hex, _image, _register


def _component(mask, minimum=8, max_noise=3):
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if count < 2:
        return None
    index = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    area = stats[index, cv2.CC_STAT_AREA]
    if area < minimum or sum(stats[i, cv2.CC_STAT_AREA] for i in range(1, count)
                             if i != index) > max(max_noise, area*.002):
        return None
    return (labels == index).astype(np.uint8)


def _flame_model(mask):
    """Regress a small jagged crown; replace the lower silhouette by a bowl."""
    ys, xs = np.nonzero(mask)
    if not len(xs):
        return None
    x0, x1, top, bottom = xs.min(), xs.max()+1., ys.min(), ys.max()+1.
    if not (x1-x0 >= 5 and bottom-top >= 8 and .4 < (x1-x0)/(bottom-top) < 1.35):
        return None
    waist = int(top+(bottom-top)*.70)
    # A narrow tongue can join the body below the nominal cut. Keep that
    # connection before selecting the crown contour, so no tongue disappears.
    while True:
        upper = mask.copy()
        upper[waist+1:] = 0
        if cv2.connectedComponents(upper.astype(np.uint8))[0] <= 2 or waist >= bottom-1:
            break
        waist += 1
    contour = max(cv2.findContours(upper, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0],
                  key=cv2.contourArea)
    # Corner detection only segments the measurements. Each output edge is a
    # fitted line; no sampled contour is stored or serialized as an SVG path.
    tolerance = max(.65, (bottom-top)*.0225)
    samples = contour[:, 0].astype(float)+.5
    at_base = np.flatnonzero(samples[:, 1] == waist+.5)
    if len(at_base) < 2:
        return None
    left = at_base[np.argmin(samples[at_base, 0])]
    right = at_base[np.argmax(samples[at_base, 0])]
    chains = []
    for direction in (-1, 1):
        indices = [left]
        while indices[-1] != right and len(indices) <= len(samples):
            indices.append((indices[-1]+direction) % len(samples))
        chains.append(samples[indices])
    upper_chain = min(chains, key=lambda a: a[:, 1].min())
    for factor in (1., 1.3, 1.6):
        crown = cv2.approxPolyDP(upper_chain.astype(np.float32), tolerance*factor, False)[:, 0].astype(float)
        if len(crown) <= 21:
            tolerance *= factor
            break
    if not 5 <= len(crown) <= 21:
        return None
    highest = np.flatnonzero(crown[:, 1] <= crown[:, 1].min()+.6)
    if (1 < len(highest) <= 3 and np.all(np.diff(highest) == 1)
            and np.ptp(crown[highest, 0]) < (bottom-top)*.15):
        # A subpixel tip may occupy a short horizontal run. Regress one apex
        # from that run instead of interpreting its two pixel corners as tips.
        crown = np.concatenate([crown[:highest[0]], crown[highest].mean(axis=0)[None],
                                crown[highest[-1]+1:]])
    # At least two pointed tongues separated by a concavity distinguish a
    # flame crown from a triangle or a smooth teardrop.
    edges = np.diff(crown, axis=0)
    turns = edges[:-1, 0]*edges[1:, 1]-edges[:-1, 1]*edges[1:, 0]
    if not ((turns > .5).sum() >= 1 and (turns < -.5).sum() >= 2):
        return None
    pointed_top = False
    for i in range(1, len(crown)-1):
        if crown[i, 1] > crown[:, 1].min()+(bottom-top)*.08:
            continue
        a, b = crown[i-1]-crown[i], crown[i+1]-crown[i]
        if np.dot(a, b) > .2*np.linalg.norm(a)*np.linalg.norm(b):
            pointed_top = True
    if not pointed_top:
        return None
    samples = upper_chain
    lines = []
    for a, b in zip(crown, crown[1:]):
        delta = b-a
        length = np.linalg.norm(delta)
        if length < 1:
            return None
        direction = delta/length
        normal = np.array([-direction[1], direction[0]])
        along = (samples-a)@direction
        near = (np.abs((samples-a)@normal) < tolerance+1) & (along > .3) & (along < length-.3)
        points = samples[near]
        if len(points) >= 3:
            center = points.mean(axis=0)
            _, _, vectors = np.linalg.svd(points-center, full_matrices=False)
            n = vectors[-1]
            lines.append((n, float(n@center)))
        else:
            lines.append((normal, float(normal@((a+b)/2))))
    fitted = crown.copy()
    for i in range(1, len(crown)-1):
        matrix = np.array([lines[i-1][0], lines[i][0]])
        if abs(np.linalg.det(matrix)) > .15:
            point = np.linalg.solve(matrix, [lines[i-1][1], lines[i][1]])
            bound = .75 if crown[i, 1] <= crown[:, 1].min()+.6 else 2.
            if np.linalg.norm(point-crown[i]) < tolerance*bound:
                fitted[i] = point
    return np.r_[fitted.ravel(), (x0+x1)/2, bottom-.25]


def flame_parts(parameters, count, color):
    crown = parameters[:2*count].reshape(-1, 2)
    left, right = crown[0], crown[-1]
    bx, by = parameters[-2:]
    lx, ly = left; rx, ry = right
    points = ' '.join(f'{x:.4f},{y:.4f}' for x, y in crown)
    # Two quarter-ellipse cubics form the rounded lower bowl. An overlapping
    # chord avoids renderer seams with the separately filled polygonal crown.
    bowl = (f'M {lx:.4f} {ly-.15:.4f} L {lx:.4f} {ly:.4f} '
            f'C {lx:.4f} {ly+(by-ly)*.5523:.4f} {bx-(bx-lx)*.5523:.4f} {by:.4f} {bx:.4f} {by:.4f} '
            f'C {bx+(rx-bx)*.5523:.4f} {by:.4f} {rx:.4f} {ry+(by-ry)*.5523:.4f} {rx:.4f} {ry:.4f} '
            f'L {rx:.4f} {ry-.15:.4f} Z')
    return (f'<polygon points="{points}" fill="{color}"/>'
            f'<path d="{bowl}" fill="{color}"/>')


def _model_outline(model, count):
    crown = model[:2*count].reshape(-1, 2)
    left, right, bottom = crown[0], crown[-1], model[-2:]
    t = np.linspace(0, 1, 12)[:, None]
    def quarter(a, b, c, d):
        return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
    first = quarter(left, [left[0], left[1]+(bottom[1]-left[1])*.5523],
                    [bottom[0]-(bottom[0]-left[0])*.5523, bottom[1]], bottom)
    second = quarter(bottom, [bottom[0]+(right[0]-bottom[0])*.5523, bottom[1]],
                     [right[0], right[1]+(bottom[1]-right[1])*.5523], right)
    return np.concatenate([crown, second[::-1], first[::-1]]).astype(np.float32)


def _light_rim_seed(pixels, background, cx, cy, radius):
    """Separate a faint concentric rim from the high-contrast disk field."""
    height, width = pixels.shape[:2]
    pad = max(1, min(height, width)//12)
    corners = np.concatenate([pixels[:pad,:pad].reshape(-1,3), pixels[:pad,-pad:].reshape(-1,3),
                              pixels[-pad:,:pad].reshape(-1,3), pixels[-pad:,-pad:].reshape(-1,3)])
    noise = np.percentile(np.max(abs(corners-background), axis=1), 95)
    threshold = min(30., max(6., noise+3.))
    mask = _component(np.max(abs(pixels-background), axis=2)>threshold, minimum=30)
    if mask is None:
        return None
    contour = max(cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea)[:,0].astype(float)+.5
    coefficients = np.linalg.lstsq(np.c_[2*contour,np.ones(len(contour))],(contour**2).sum(axis=1),rcond=None)[0]
    center = coefficients[:2]
    outer = float(np.sqrt(max(0.,coefficients[2]+center@center)))
    if (not radius+.75 < outer < radius*1.15 or np.linalg.norm(center-[cx,cy])>.5
            or np.mean(abs(np.linalg.norm(contour-center,axis=1)-outer))>max(.7,outer*.035)):
        return None
    yy,xx = np.indices((height,width),dtype=float)
    distance = np.hypot(xx+.5-cx,yy+.5-cy)
    shell = pixels[(distance>radius+.5)&(distance<outer-.3)]
    if len(shell)<12:
        return None
    rim = np.median(shell,axis=0)
    if np.min(rim)<190:
        return None
    seed_radius,stroke = (radius+outer)/2,min(3.,outer-radius+.6)
    extent = seed_radius+stroke/2
    if not (0<=cx-extent and cx+extent<=width and 0<=cy-extent and cy+extent<=height):
        return None
    return seed_radius,stroke,rim


def _interior_shade(pixels, outer, inner, evidence, fill, missing):
    """Measure one low-contrast paint transition inside the outer flame."""
    options = []
    height,width = outer.shape
    for line, score in zip(evidence.lines,missing['lines']):
        if not line['reliable_geometry'] or score['loss']<=.5:
            continue
        a,b = line['points']
        centers = a+np.linspace(.15,.85,12)[:,None]*(b-a)
        samples = []
        for sign in (-1,1):
            points = centers+sign*1.5*line['normal']
            x,y = np.rint(points).astype(int).T
            # Repeated interpolated samples on a tiny segment cannot establish
            # an independent paint transition with two robust color estimates.
            if len(np.unique(np.c_[x,y],axis=0))<6:
                break
            if (np.any(x<0) or np.any(x>=width) or np.any(y<0) or np.any(y>=height)
                    or np.mean((outer[y,x]>0)&(inner[y,x]==0))<.9):
                break
            samples.append(np.median(pixels[y,x],axis=0))
        if len(samples)!=2 or any(np.linalg.norm(color-fill)>80 for color in samples):
            continue
        contrast = np.linalg.norm(samples[1]-samples[0])
        if 10<contrast<80:
            options.append((score['loss'],centers.mean(axis=0)+.5,line['normal'],samples))
    if not options:
        return None
    _,center,normal,colors = max(options,key=lambda item:item[0])
    return center-1.5*normal,center+1.5*normal,np.asarray(colors)-fill


def fit_flame_disk(width, height, *, description, image, render_fn, error_fn):
    text = normalize_description(description, orientations=True).casefold()
    if not gradient_direction(text, 'senkrecht'):
        return None
    if not all(word in text for word in ('kreis', 'senkrecht', 'verlauf', 'flamme', 'aufrecht',
                                         'gefüllt', 'zungen', 'spitz', 'rund', 'inner', 'kleinere', 'helle')):
        return None
    if re.search(r'\b(?:ohne|kein\w*|nicht|zusätzlich|diagonal|umgekehrt|dreieck|schriftzeichen)\b',
                 text.replace('keine schriftzeichen', '')):
        return None
    pixels = _image(width, height, image)
    if pixels is None:
        return None
    background = np.median(np.r_[pixels[0], pixels[-1], pixels[:, 0], pixels[:, -1]], axis=0)
    disk = _component(np.max(abs(pixels-background), axis=2) > 30, minimum=30)
    if disk is None:
        return None
    contour = max(cv2.findContours(disk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0].astype(float)+.5
    coefficients = np.linalg.lstsq(np.c_[2*contour, np.ones(len(contour))],
                                   np.sum(contour**2, axis=1), rcond=None)[0]
    cx, cy = coefficients[:2]
    radius = float(np.sqrt(max(0., coefficients[2]+cx*cx+cy*cy)))
    if radius < 10 or np.mean(np.abs(np.linalg.norm(contour-[cx, cy], axis=1)-radius)) > max(.7, radius*.035):
        return None
    yy, xx = np.indices((height, width), dtype=float)
    distance = np.hypot(xx+.5-cx, yy+.5-cy)
    t = (yy+.5-(cy-radius))/(2*radius)
    exposed = (distance < radius*.87) & (abs(xx+.5-cx) > radius*.67)
    if exposed.sum() < 12:
        return None
    colors = np.linalg.lstsq(np.c_[1-t[exposed], t[exposed]], pixels[exposed], rcond=None)[0]
    field = (1-t[..., None])*colors[0]+t[..., None]*colors[1]
    if np.max(abs(colors[0]-colors[1])) < 8:
        return None
    outer = _component((np.max(abs(pixels-field), axis=2) > 45) & (distance < radius*.95))
    if outer is None:
        return None
    core = cv2.erode(outer, np.ones((3, 3), np.uint8)).astype(bool)
    if core.sum() < 12:
        return None
    fill = np.median(pixels[core], axis=0)
    inner_region = cv2.erode(outer, np.ones((5, 5), np.uint8)).astype(bool)
    flame_rows = np.nonzero(outer)[0]
    lower_interior = yy+.5 > flame_rows.min()+(flame_rows.max()+1-flame_rows.min())*.33
    inner = _component(core & lower_interior & (np.mean(pixels-fill, axis=2) > 35), max_noise=8)
    if inner is None or inner.sum() > outer.sum()*.65:
        return None
    outer_p, inner_p = _flame_model(outer), _flame_model(inner)
    if outer_p is None or inner_p is None:
        return None
    clean = inner_region & ~cv2.dilate(inner, np.ones((3, 3), np.uint8)).astype(bool)
    inner_core = cv2.erode(inner, np.ones((3, 3), np.uint8)).astype(bool)
    outside = (distance < radius*.88) & ~cv2.dilate(outer, np.ones((3, 3), np.uint8)).astype(bool)
    if not clean.any() or not inner_core.any() or not outside.any():
        return None
    fill, light = np.median(pixels[clean], axis=0), np.median(pixels[inner_core], axis=0)
    if (np.percentile(np.max(abs(pixels[outside]-field[outside]), axis=1), 95) > 30
            or np.percentile(np.max(abs(pixels[clean]-fill), axis=1), 95) > 40):
        return None
    unexplained = inner_region & ~cv2.dilate(inner, np.ones((5, 5), np.uint8)).astype(bool)
    unexplained &= np.max(abs(pixels-fill), axis=2) > 80
    count, _, stats, _ = cv2.connectedComponentsWithStats(unexplained.astype(np.uint8))
    if count > 1 and stats[1:, cv2.CC_STAT_AREA].max() >= 3:
        return None
    rim = np.median(pixels[(distance > radius*.94) & (distance < radius*1.01)], axis=0)
    n, k = (len(outer_p)-2)//2, (len(inner_p)-2)//2
    geometry = 4+len(outer_p)+len(inner_p)
    disk_radius, rim_width = radius-.3, 1.
    observed_rim = _light_rim_seed(pixels,background,cx,cy,radius)
    if observed_rim is not None:
        disk_radius,rim_width,rim = observed_rim
        # Keep the observed vertical field after the stroke centre moves out.
        seed_t = (yy+.5-(cy-disk_radius))/(2*disk_radius)
        colors = np.linalg.lstsq(np.c_[1-seed_t[exposed],seed_t[exposed]],pixels[exposed],rcond=None)[0]
    p = np.r_[cx, cy, disk_radius, rim_width, outer_p, inner_p, colors.ravel(), rim, fill, light, background]

    shade = None

    def build(p):
        cx, cy, r, sw = p[:4]
        top, bottom, rim, fill, light, background = p[geometry:].reshape(-1, 3)
        paint,outer_fill = '',_hex(fill)
        if shade is not None:
            a,b,offsets = shade
            paint = (f'<linearGradient id="flame_shade" gradientUnits="userSpaceOnUse" '
                     f'x1="{a[0]:.4f}" y1="{a[1]:.4f}" x2="{b[0]:.4f}" y2="{b[1]:.4f}">'
                     f'<stop offset="0" stop-color="{_hex(fill+offsets[0])}"/>'
                     f'<stop offset="1" stop-color="{_hex(fill+offsets[1])}"/></linearGradient>')
            outer_fill = 'url(#flame_shade)'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                '<defs><linearGradient id="disk_color" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="{_hex(top)}"/><stop offset="1" stop-color="{_hex(bottom)}"/>'
                '</linearGradient>'+paint+'</defs>'
                f'<rect width="{width}" height="{height}" fill="{_hex(background)}"/>'
                f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="{r:.4f}" fill="url(#disk_color)" stroke="{_hex(rim)}" stroke-width="{sw:.4f}"/>'
                +flame_parts(p[4:4+len(outer_p)], n, outer_fill)
                +flame_parts(p[4+len(outer_p):geometry], k, _hex(light))+'</svg>\n')

    def valid(p):
        cx, cy, r, sw = p[:4]
        if not (np.isfinite(p).all() and r > 8 and .1 <= sw <= 3
                and 0 <= cx-r-sw/2 and cx+r+sw/2 <= width
                and 0 <= cy-r-sw/2 and cy+r+sw/2 <= height):
            return False
        for model, count in ((p[4:4+len(outer_p)], n), (p[4+len(outer_p):geometry], k)):
            crown = model[:2*count].reshape(-1, 2)
            bx, by = model[-2:]
            if not (crown[0, 0] < bx < crown[-1, 0] and by > max(crown[0, 1], crown[-1, 1])
                    and np.all(np.linalg.norm(crown-[cx, cy], axis=1) < r-sw/2)
                    and np.hypot(bx-cx, by-cy) < r-sw/2):
                return False
        outside = _model_outline(p[4:4+len(outer_p)], n)
        inside = _model_outline(p[4+len(outer_p):geometry], k)
        return all(cv2.pointPolygonTest(outside, tuple(map(float, point)), False) > 0 for point in inside)

    from src.iCCModules.imageCompositeConverterLineEvidence import line_evidence
    evidence = line_evidence(pixels.astype(np.uint8))
    # Extend only the newly supported light-rim hypothesis. Without evidence
    # for that model, preserve the established plain-disk registration exactly.
    if observed_rim is not None:
        unshaded = render_fn(build(p),width,height)
        if unshaded is not None:
            shade = _interior_shade(pixels,outer,inner,evidence,fill,evidence.measure(unshaded))

    # A newly inferred paint transition needs a contrast reserve: different
    # antialiasing renderers must not turn a borderline fit into lost ink.
    # A five-point reserve still exported a failing thin crown edge under
    # librsvg; require a ten-point reserve before early acceptance instead.
    line_target = .4 if shade is not None else .5

    def stable_lines(raster):
        return all(line['loss']<=line_target for line in evidence.measure(raster)['lines'] if line['reliable'])

    def fit_loss(reference, raster):
        # Thin crown edges must survive the same line-evidence gate used at
        # publication; whole-image color error alone hides missing tongues.
        lines = evidence.measure(raster)
        violations = sum(max(0., line['loss']-line_target) for line in lines['lines'] if line['reliable'])
        return float(error_fn(reference, raster))+30*violations

    def line_seeds():
        # Reliable straight-edge evidence can span a raster-rounded crown
        # corner. Move existing endpoints together; never add contour points.
        for line in evidence.lines:
            if not line['reliable_geometry']:
                continue
            # OpenCV line positions address pixel centres by array index;
            # SVG centres are half a pixel further along both axes.
            segment = np.asarray(line['points'], dtype=float)+.5
            direction = segment[1]-segment[0]
            if np.linalg.norm(direction) < 3:
                continue
            options = []
            for start, count in ((4, n), (4+len(outer_p), k)):
                crown = p[start:start+2*count].reshape(-1, 2)
                for index in range(count-1):
                    edge = crown[index+1]-crown[index]
                    denominator = np.linalg.norm(edge)*np.linalg.norm(direction)
                    if denominator <= 0 or abs(np.dot(edge, direction))/denominator < .85:
                        continue
                    ordered = segment if np.dot(edge, direction) > 0 else segment[::-1]
                    distances = np.linalg.norm(crown[index:index+2]-ordered, axis=1)
                    if distances.max() <= 4:
                        options.append((distances.sum(), start+2*index, ordered))
            if options:
                _, index, ordered = min(options, key=lambda item:item[0])
                candidate = p.copy()
                candidate[index:index+4] = ordered.ravel()
                yield candidate

    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    session = current_search()
    # Improving intermediate fits still need renders for full-scene validation.
    # Keep that work inside the original allowance, also on faster runners
    # that hit the render cap before the wall-clock finalization reserve.
    if shade is not None:
        # The SVG serializer uses four decimal places. Do not seed the search
        # order with invisible LAPACK rounding differences below that precision.
        p = np.round(p, 4)
    fit_budget = (max(1, session.render_budget-session.renderings-12)
                  if shade is not None and session is not None else None)
    return _register(p, geometry, build, valid, pixels.astype(np.uint8), render_fn, error_fn,
                     'raster_flame_disk_registration',preserve_initial_error=True,
                     satisfactory_fn=lambda parameters,measured:valid(parameters) and (shade is None or stable_lines(measured[3])),
                     eager_satisfactory=True,reconsider_after=0,loss_fn=fit_loss,
                     initial_candidates=line_seeds(), max_evaluations=fit_budget,
                     stall_seconds=2. if shade is not None else None)
