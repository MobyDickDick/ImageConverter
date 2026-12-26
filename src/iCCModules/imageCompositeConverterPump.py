"""Register a circular pump body and one filled triangle from raster evidence."""
from __future__ import annotations
from src.iCCModules.imageCompositeConverterNativeRegistration import native_renderer, register_native, description_supported

import copy
import re

import cv2
import numpy as np


def _color(bgr):
    return '#' + ''.join(f'{int(v):02x}' for v in np.clip(np.rint(bgr[::-1]), 0, 255))


def fit_pump_geometry(geometry_ir, *, image, description, render_fn, error_fn, strict_direction=False):
    """Infer colors/geometry, then accept only improving render comparisons.

    This deliberately narrow hypothesis requires an elliptical outer contour
    and a single, contrasting, approximately triangular region. Text, extra
    objects, and explicit directional contradictions cannot be fitted away.
    """
    render_fn = native_renderer(render_fn, image)
    kinds = [e.get('kind') for e in geometry_ir]
    if kinds != ['CircleBackground', 'PumpTriangleGlyph']:
        return None
    text = str(description).casefold()
    outline = geometry_ir[1].get('fill') == 'none'
    if any(word in text for word in ('text', 'beschrift', 'buchstab', 'griff', 'anschluss', 'verlauf')):
        return None
    description_supported()
    arr = np.asarray(image)
    if arr.ndim != 3 or arr.shape[2] != 3 or min(arr.shape[:2]) < 12:
        return None
    height, width = arr.shape[:2]
    foreground = (np.min(arr, axis=2) < 210).astype(np.uint8)
    contours, _ = cv2.findContours(foreground, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    if len(contour) < 5 or cv2.contourArea(contour) < width*height*.2:
        return None
    (cx, cy), (diameter_a, diameter_b), _ = cv2.fitEllipse(contour)
    if not .85 <= diameter_a/diameter_b <= 1.18:
        return None
    # A circle remains a circle even if the contour fit's axes have rotated.
    radius = (diameter_a+diameter_b)/4
    points = contour[:, 0, :].astype(float)
    residual = np.abs(np.linalg.norm(points-[cx, cy], axis=1)-radius)
    if np.percentile(residual, 90) > max(1.5, radius*.08):
        return None
    yy, xx = np.indices((height, width))
    radial = np.hypot(xx-cx, yy-cy)/radius
    pixels = arr.astype(float)
    core = radial < .78
    values = pixels[core]
    # Deterministic two-color clustering; no global RNG or external templates.
    luminance = values.mean(axis=1)
    centers = np.array([values[np.argmin(luminance)], values[np.argmax(luminance)]])
    for _ in range(16):
        labels = np.argmin(np.sum((values[:, None]-centers)**2, axis=2), axis=1)
        if any(np.sum(labels == label) < 5 for label in (0, 1)):
            return None
        updated = np.array([np.median(values[labels == label], axis=0) for label in (0, 1)])
        if np.max(np.abs(updated-centers)) < .1:
            break
        centers = updated
    if np.linalg.norm(centers[0]-centers[1]) < 35:
        return None
    all_labels = np.argmin(np.sum((pixels[:, :, None]-centers)**2, axis=3), axis=2)
    triangles = []
    for label in (0, 1):
        mask = ((all_labels == label) & (radial < (1.01 if outline else .91))).astype(np.uint8)
        regions, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if outline:
            if np.mean(centers[label]) < 180:
                continue
            contours_with_holes, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
            regions = [] if hierarchy is None else [
                c for c, h in zip(contours_with_holes, hierarchy[0]) if h[3] >= 0
            ]
        for region in regions:
            hull = cv2.convexHull(region)
            polygon = cv2.approxPolyDP(hull, cv2.arcLength(hull, True)*.06, True)
            area = cv2.contourArea(polygon)
            if len(polygon) != 3 or not .12 < area/(np.pi*radius**2) < .55:
                continue
            # A curved disk segment can simplify to three hull vertices too.
            # Its area exceeds that triangle; reject both underfilled regions
            # and the curved complement rather than treating it as a glyph.
            if not .8 <= cv2.contourArea(region)/area <= 1.25:
                continue
            triangles.append((area, label, polygon[:, 0, :].astype(float)))
    if len(triangles) != 1:
        return None
    _, triangle_label, vertices = triangles[0]
    if outline:
        # Hole vertices describe the inside edge; seed the stroke centre.
        center = vertices.mean(axis=0)
        vertices = center + (vertices-center)*1.05
    # Absolute directions are hard constraints; historical relative rotation
    # prose is not reinterpreted as an absolute direction without a base pose.
    direction = re.search(r'(?:spitze|zeigt|weisend)[^.;]*?nach\s+(rechts|links|oben|unten)', text)
    if direction:
        axis = 0 if direction[1] in ('rechts', 'links') else 1
        sign = 1 if direction[1] in ('rechts', 'unten') else -1
        tip_index = np.argmax(sign*vertices[:, axis])
        base = np.delete(vertices, tip_index, axis=0)
        if abs(base[0, axis]-base[1, axis]) > radius*.2:
            return None
    outer = (radial > .9) & (radial < 1.02)
    stroke = np.median(pixels[outer], axis=0)
    params = [cx+.5, cy+.5, radius, max(.5, radius*.06), *vertices.reshape(-1)+.5]
    if outline:
        params.append(params[3])
    geometry_count = len(params)
    colors = [centers[1-triangle_label], stroke, centers[triangle_label]]
    from src.iCCModules.imageCompositeConverterPrimitivePaint import primitive_paint_claims
    gray_rim = any(claim.get('kind') == 'circle' and claim.get('stroke_family') == 'gray'
                   for claim in primitive_paint_claims(description))
    bind_tip_axis = bool(strict_direction)
    horizontal_symmetry = bool(re.search(r'(?:horizontal|waagerecht)\w* symmetrieachse', text))
    vertical_symmetry = bool(re.search(r'(?:vertikal|senkrecht)\w* symmetrieachse', text))
    symmetry_axis = (0 if horizontal_symmetry else 1) if horizontal_symmetry != vertical_symmetry else None

    def build(p, palette):
        x, y, r, sw = p[:4]
        result = copy.deepcopy(geometry_ir)
        rim = np.full(3, np.mean(palette[1])) if gray_rim else palette[1]
        result[0].update(bbox=[(x-r)/width, (y-r)/height, 2*r/width, 2*r/height],
                         fill=_color(palette[0]), stroke=_color(rim), stroke_width=sw/min(width, height))
        vertex_points = np.asarray(p[4:10]).reshape(3, 2)
        # Bind the declared tip axis and its perpendicular base before
        # scoring; independent vertex probes must not rotate that contract.
        if bind_tip_axis and direction and not outline:
            vertex_points = vertex_points.copy()
            tip = int(np.argmax(sign*vertex_points[:, axis]))
            base_indices = [i for i in range(3) if i != tip]
            vertex_points[tip,1-axis] = np.mean(vertex_points[base_indices,1-axis])
            vertex_points[base_indices,axis] = np.mean(vertex_points[base_indices,axis])
        if outline and symmetry_axis is not None:
            if direction is None or axis == symmetry_axis:
                center = np.array([x, y])
                perpendicular = 1-symmetry_axis
                tip = (int(np.argmax(sign*vertex_points[:, axis])) if direction else
                       int(np.argmin(abs(vertex_points[:, perpendicular]-center[perpendicular]))))
                base_indices = [i for i in range(3) if i != tip]
                span = np.mean(abs(vertex_points[base_indices, perpendicular]-center[perpendicular]))
                base_axis = np.mean(vertex_points[base_indices, symmetry_axis])
                vertex_points = vertex_points.copy()
                vertex_points[tip, perpendicular] = center[perpendicular]
                vertex_points[base_indices, symmetry_axis] = base_axis
                vertex_points[base_indices, perpendicular] = center[perpendicular]+np.array([-span, span])
        if outline and re.search(r'(?:spitzen|ecken)[^.]*berühren den kreisrand', text):
            offsets = vertex_points - [x, y]
            vertex_points = [x, y] + offsets*r/np.linalg.norm(offsets, axis=1)[:, None]
        result[1].update(points=[[float((px-(x-r))/(2*r)), float((py-(y-r))/(2*r))]
                                 for px, py in vertex_points], fill='none' if outline else _color(palette[2]),
                         source='raster_circle_triangle_v1')
        if outline:
            result[1].update(stroke=_color(palette[2]), stroke_width=p[10]/min(width, height))
        return result

    def measure(p, palette):
        x, y, r, sw = p[:4]
        verts = np.asarray(p[4:10]).reshape(3, 2)
        if r <= 2 or sw < 0 or sw > r*.25 or np.any(np.linalg.norm(verts-[x,y], axis=1) > r*1.03):
            return None
        if outline and not .1 <= p[10] <= r*.25:
            return None
        if direction:
            tip = int(np.argmax(sign*verts[:, axis]))
            opposite = np.delete(verts, tip, axis=0)
            if (abs(opposite[0,axis]-opposite[1,axis]) > r*.2 or
                    sign*(verts[tip,axis]-opposite[:,axis].mean()) <= r*.2):
                return None
        candidate = build(p, palette)
        rendered = render_fn(candidate)
        return None if rendered is None else (float(error_fn(rendered)), candidate, rendered)

    best = measure(params, colors)
    if best is None:
        return None
    initial_error = best[0]
    for step in (1., .5, .25):
        for index in range(len(params)):
            for delta in (-step, step):
                candidate = params.copy()
                candidate[index] += delta
                measured = measure(candidate, colors)
                if measured is not None and measured[0] < best[0]-1e-9:
                    params, best = candidate, measured
    for step in (16., 8., 4.):
        for color_index in range(3):
            for channel in range(3):
                for delta in (-step, step):
                    palette = [color.copy() for color in colors]
                    palette[color_index][channel] = np.clip(palette[color_index][channel]+delta, 0, 255)
                    measured = measure(params, palette)
                    if measured is not None and measured[0] < best[0]-1e-9:
                        colors, best = palette, measured
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    # Keep already satisfactory analytic registrations byte-identical for
    # existing callers. Complete scene selection can request the exact tip
    # axis; unfinished raster fits also benefit from that constrained repair.
    if (not bind_tip_axis and direction and not outline
            and not pixel_quality(arr,best[2])['passed']):
        bind_tip_axis = True
        repaired = measure(params, colors)
        if repaired is not None and repaired[0] <= initial_error+1e-9:
            best = repaired
        else:
            bind_tip_axis = False
    # Small subpixel/paint residuals can miss a foreground gate even when
    # whole-image error is low. Refine only unfinished fits, within the
    # existing source budget and the same native parameterization.
    if not pixel_quality(arr,best[2])['passed']:
        for step in (.125,.0625):
            for index in range(len(params)):
                for delta in (-step,step):
                    candidate=params.copy();candidate[index]+=delta
                    measured=measure(candidate,colors)
                    if measured is not None and measured[0]<best[0]-1e-9:
                        params,best=candidate,measured
        for step in (2.,1.):
            for color_index in range(3):
                for channel in range(3):
                    for delta in (-step,step):
                        palette=[color.copy() for color in colors]
                        palette[color_index][channel]=np.clip(palette[color_index][channel]+delta,0,255)
                        measured=measure(params,palette)
                        if measured is not None and measured[0]<best[0]-1e-9:
                            colors,best=palette,measured
    coordinates = np.r_[params, np.asarray(colors).ravel()]
    coordinates, best, adapter = register_native(coordinates, best,
        lambda v: measure(v[:geometry_count], v[geometry_count:].reshape(3, 3)), image=image, source='pump',
        names=('circle_x', 'circle_y', 'radius', 'stroke',
               *(f'triangle_{i}_{axis}' for i in range(3) for axis in ('x', 'y')),
               *(('triangle_stroke',) if outline else ()),
               *(f'{role}_{c}' for role in ('body', 'rim', 'triangle') for c in 'bgr')),
        steps=[1.]*geometry_count+[8.]*9,
        valid=lambda v: np.all((v[geometry_count:] >= 0) & (v[geometry_count:] <= 255)))
    return {'geometry_ir': best[1], 'rendered': best[2], 'final_error': best[0],
            'initial_error': initial_error, 'source': 'raster_circle_triangle_v1', 'search_adapter': adapter}
