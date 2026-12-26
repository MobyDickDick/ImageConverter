"""Observe two vertical shafts, triangular heads and an optional crossbar.

Only native rectangles/triangles are emitted. Every primitive needs raster
support; row samples estimate geometry, never become output paths.
"""
from __future__ import annotations

import re
import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterDualArrowBadge import looksLikeDualArrowDescriptionImpl
from src.iCCModules.imageCompositeConverterFilledSymbols import _register, _hex
from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    normalize_description, horizontal_bar_colors, arrow_head_directions, description_assertions,
)


def _runs(indices):
    return [part for part in np.split(indices, np.flatnonzero(np.diff(indices) > 1)+1) if len(part)]


def fit_arrow_pair(width, height, *, description, image, render_fn, error_fn, draft=False):
    """Fit observed primitives; draft mode cannot certify description/quality."""
    result = _fit_arrow_pair(width, height, description=description, image=image,
                             render_fn=render_fn, error_fn=error_fn, recover_weak=False, draft=draft)
    if result is not None:
        return result
    return _fit_arrow_pair(width, height, description=description, image=image,
                           render_fn=render_fn, error_fn=error_fn, recover_weak=True, draft=draft)


def _fit_arrow_pair(width, height, *, description, image, render_fn, error_fn, recover_weak, draft=False):
    text = ' '.join(normalize_description(description).casefold().split())
    if not looksLikeDualArrowDescriptionImpl(text):
        return None
    arr = np.asarray(image)
    if arr.shape != (height, width, 3) or min(width, height) < 10:
        return None
    pixels = arr.astype(float)
    b, g, r = pixels.transpose(2, 0, 1)
    masks = [(b > r+30) & (b > g+15), (r > b+30) & (r > g+30)]
    geometries, colors, bars, centers = [], [], [], []
    for color_index, mask in enumerate(masks):
        ys, xs = np.where(mask)
        if len(xs) < 12 or np.ptp(ys) < 12:
            return None
        # A shaft needs a long, independently observed vertical run.
        counts = mask.sum(axis=0)
        columns = np.flatnonzero(counts > counts.max()*.7)
        if len(_runs(columns)) != 1 or counts.max() < np.ptp(ys)*.45:
            return None
        # Chroma subsampling can turn a subpixel shaft almost grey for a
        # few JPEG rows. Recover only weak same-hue evidence beside the
        # independently established shaft columns, never arbitrary marks.
        if recover_weak:
            weak = ((b > r+5) & (b > g+3) if color_index == 0
                    else (r > b+5) & (r > g+3))
            near_shaft = np.zeros(width, dtype=bool)
            near_shaft[max(0, columns[0]-1):min(width, columns[-1]+2)] = True
            mask = mask | (weak & near_shaft[None, :] & (np.min(pixels, axis=2) < 230))
            masks[color_index] = mask
            ys, xs = np.where(mask)
        color = np.percentile(pixels[mask], 5, axis=0)
        colors.extend(color)
        # White-background coverage resolves subpixel line width and center.
        channel = int(np.argmin(color))
        color_support = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        alpha = np.clip((255-pixels[:, :, channel]) / max(1, 255-color[channel]), 0, 1)*color_support
        row_width = mask.sum(axis=1)
        thin = np.flatnonzero((row_width > 0) & (row_width <= max(3, len(columns)+1)))
        if len(thin) < np.ptp(ys)*.4:
            return None
        shaft_rows = thin[(thin > np.percentile(ys, 10)) & (thin < np.percentile(ys, 65))]
        if len(shaft_rows) < 3:
            return None
        profile = np.median(alpha[shaft_rows], axis=0)
        sw = float(profile.sum())
        cx = float(np.dot(profile, np.arange(width)+.5)/max(sw, 1e-9))
        centers.append(cx)
        broad = _runs(np.flatnonzero(row_width > max(3, len(columns)+1)))
        # A viewport crop can leave only three widening rows of a head.
        heads = [run for run in broad if len(run) >= 3 and np.ptp(row_width[run]) >= 2
                 and abs(np.median([np.flatnonzero(mask[y]).mean()+.5 for y in run])-cx) <= max(2, sw*2)]
        if len(heads) != 1:
            return None
        head = heads[0]
        left = np.array([np.flatnonzero(mask[y])[0] for y in head], float)
        right = np.array([np.flatnonzero(mask[y])[-1]+1 for y in head], float)
        lf, rf = np.polyfit(head+.5, left, 1), np.polyfit(head+.5, right, 1)
        if lf[0]*rf[0] >= 0 or abs(lf[0]-rf[0]) < .3-1e-9:
            return None
        if max(np.mean(abs(np.polyval(lf, head+.5)-left)),
               np.mean(abs(np.polyval(rf, head+.5)-right))) > .8:
            return None
        tip = float((rf[1]-lf[1])/(lf[0]-rf[0]))
        down = lf[0] > 0
        base = float(head[0] if down else head[-1]+1)
        tcx = float(np.polyval(lf, tip))
        half = float((np.polyval(rf, base)-np.polyval(lf, base))/2)
        if half <= sw or abs(tcx-cx) > max(1.5, sw):
            return None
        # Bottom heads may overlap the shaft; hidden endpoints are not fitted.
        if head.mean() < np.mean(ys) or abs(tip-base) > np.ptp(ys)*.4:
            return None
        geometries.extend([cx, float(ys.min()), float((tip+base)/2), sw, tcx, tip, base, half])
        for run in broad:
            if run is head:
                continue
            # JPEG ringing can split one or two widening tip rows from the
            # main head. Accept only small, centered fragments immediately
            # next to that observed triangle; a detached mark or bar remains
            # unsupported and must not disappear from the reconstruction.
            if (len(run) <= 2 and np.min(abs(run[:, None]-head[None, :])) <= 3
                    and row_width[run].max() <= row_width[head].max()
                    and all(abs(np.flatnonzero(mask[y]).mean()+.5-cx) <= max(2, sw*2)
                            for y in run)):
                continue
            if len(run) > max(3, sw*4) or row_width[run].max() < width*.4:
                return None
            bar_profile = alpha[run].sum(axis=0)
            occupied = np.flatnonzero(bar_profile > .1)
            by_profile = alpha[:, occupied].sum(axis=1)
            by_profile[:run[0]] = 0
            by_profile[run[-1]+1:] = 0
            bar_height = float(np.median(alpha[run][:, occupied].sum(axis=0)))
            by = float(np.dot(by_profile, np.arange(height)+.5)/max(by_profile.sum(), 1e-9)-bar_height/2)
            bars.append((len(geometries)//8-1, [float(occupied[0]), by, float(occupied[-1]+1), bar_height]))
    if len(bars) > 1 or (geometries[5] > geometries[6]) == (geometries[13] > geometries[14]):
        return None
    # Bind each head direction to the preceding side, not to every side word
    # anywhere in its clause. A whole-motif translation can append "nach links"
    # after "rechts Spitze nach oben" without an intervening full stop. Commas
    # may separate a side/color from its head direction; full clauses may not.
    head_directions = arrow_head_directions(description)
    order = np.argsort(centers)
    for side, index in zip(('links', 'rechts'), order):
        color = ('blau', 'rot')[index]
        if not draft and re.search(side+r'\s*[:,]?\s*(?:ist\s+)?'+('rot' if color == 'blau' else 'blau')+r'(?:e[nrsm]?)?\b', text):
            return None
        # Adjectival subjects can name both primitives before their color:
        # "Die linke Linie und das linke Dreieck ist rot."
        adjective = 'linke' if side == 'links' else 'rechte'
        subject_colors = re.findall(
            r'\b'+adjective+r'[nrsm]?\s+(?:linie|dreieck)\b[^.;!?]*?\b(?:ist|sind)\s+(rot|blau)\b', text)
        if not draft and any(stated != color for stated in subject_colors):
            return None
        directions = [direction for stated_side, direction in head_directions
                      if stated_side.startswith(side[:-1])]
        expected = 'unten' if geometries[index*8+5] > geometries[index*8+6] else 'oben'
        if not draft and directions != [expected]:
            return None
    wants_bar = 'horizontal' in text or 'waagerecht' in text
    if not draft and wants_bar != bool(bars):
        return None
    bar_colors = horizontal_bar_colors(description)
    if not draft and bars and bar_colors and bar_colors != {('blue', 'red')[bars[0][0]]}:
        return None
    foreground = np.min(pixels, axis=2) < 220
    supported = cv2.dilate((masks[0] | masks[1]).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    unexplained = foreground & ~supported
    if unexplained.sum() > max(2, foreground.sum()*.01):
        return None
    parameters = geometries + ([*bars[0][1]] if bars else []) + colors
    full_geometry_count = geometry_count = 16+4*len(bars)
    equal_width = description_assertions(description).get('equal_stroke_width', False)
    if equal_width:
        # Fit one width for all observed shafts/bars. Projecting only the final
        # SVG would invalidate its measured raster and optimized loss.
        width_indices = [3, 11] + ([19] if bars else [])
        parameters[3] = float(np.median([parameters[i] for i in width_indices]))
        if bars:
            parameters[17] += parameters[19]/2  # Search the crossbar center.
        retained = [i for i in range(len(parameters)) if i not in width_indices[1:]]
        full_parameter_count = len(parameters)
        parameters = [parameters[i] for i in retained]
        geometry_count -= len(width_indices)-1

    def unpack(p):
        if not equal_width:
            return p
        expanded = np.empty(full_parameter_count)
        expanded[retained] = p
        expanded[width_indices[1:]] = expanded[3]
        return expanded

    clip_heads = True

    def build(p):
        p = unpack(p)
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">']
        for index in range(2):
            cx, top, bottom, sw, tcx, tip, base, half = p[index*8:index*8+8]
            color = _hex(np.array(p[full_geometry_count+index*3:full_geometry_count+index*3+3]))
            left, right = np.clip([cx-sw/2, cx+sw/2], 0, width)
            top, bottom = np.clip([top, bottom], 0, height)
            parts.append(f'<rect x="{left:.6f}" y="{top:.6f}" width="{right-left:.6f}" height="{bottom-top:.6f}" fill="{color}"/>')
            # Raster edge coverage can put the estimated triangle just beyond
            # the viewport. Keep its native vertices in the observed canvas so
            # publication does not rescale the shafts and the whole assembly.
            if clip_heads:
                tcx = float(np.clip(tcx, 0, width))
                half = min(half, tcx, width-tcx)
            points = [(tcx, tip), (tcx-half, base), (tcx+half, base)]
            points = ' '.join(f'{np.clip(x, 0, width) if clip_heads else x:.6f},{np.clip(y, 0, height) if clip_heads else y:.6f}'
                              for x, y in points)
            parts.append(f'<polygon points="{points}" fill="{color}"/>')
        if bars:
            x1, y, x2, h = p[16:20]
            if equal_width:
                y -= h/2
            x1, x2 = np.clip([x1, x2], 0, width)
            y, bottom = np.clip([y, y+h], 0, height)
            index = bars[0][0]
            color = _hex(np.array(p[full_geometry_count+index*3:full_geometry_count+index*3+3]))
            parts.append(f'<rect x="{x1:.6f}" y="{y:.6f}" width="{x2-x1:.6f}" height="{bottom-y:.6f}" fill="{color}"/>')
        return ''.join(parts)+'</svg>'

    def valid(p):
        p = unpack(p)
        for index in range(2):
            cx, top, bottom, sw, tcx, tip, base, half = p[index*8:index*8+8]
            if not (-2 <= top < bottom <= height+2 and .3 <= sw <= width*.15
                    and half > sw and abs(tip-base) >= 3 and abs(tcx-cx) <= 2
                    and abs(tip-base) < height*.4):
                return False
        return not bars or (p[18] > p[16] and .3 <= p[19] <= 4)

    background = np.median(np.concatenate((pixels[0], pixels[-1], pixels[:,0], pixels[:,-1])),axis=0)
    observed = np.max(abs(pixels-background), axis=2) > 25

    def loss(reference, rendered):
        predicted = np.max(abs(rendered.astype(float)-background), axis=2) > 25
        # Near-equal coverage of adjacent shaft pixels can have a tiny RGB
        # error while Canny locates a different edge (especially after JPEG
        # compression). Guide subpixel refinement with the acceptance metric
        # too, so an accurate native fit is not discarded for the old fallback.
        edge = pixel_quality(reference, rendered)['edge_alignment']
        return float(np.mean((reference.astype(float)-rendered.astype(float))**2)
                     + 1000*np.mean(observed ^ predicted) + 25*(1-edge))

    result = _register(parameters, geometry_count, build, valid, arr, render_fn, error_fn,
                       'raster_arrow_pair_v1', loss_fn=loss,
                       # Try the native crop correction before a general
                       # portfolio can consume the whole image deadline.
                       allow_portfolio=False, reconsider_after=0,
                       preserve_initial_error=True, seeded_order=False,
                       eager_satisfactory=not draft,
                       satisfactory_fn=(None if draft else lambda p, m: pixel_quality(arr, m[3])['passed']),
                       refinement_steps=(1., .5, .25, .125, .0625, .03125))
    if result is None:
        return None
    quality = pixel_quality(arr, result['rendered'])
    if not draft and quality and not quality['passed']:
        # Clipping individual triangle vertices changes the observed slopes.
        # A viewport crop must clip the native triangle as a whole instead.
        # Retry only failed fits, keeping established successful fits intact.
        clip_heads = False
        recovered = _register(result['parameters'], geometry_count, build, valid, arr, render_fn, error_fn,
                              'raster_arrow_pair_v1', loss_fn=loss,
                              initial_error_bound=result['initial_error'], preserve_initial_error=True,
                              refinement_steps=(.5, .25, .125, .0625, .03125),
                              allow_portfolio=False, seeded_order=False,
                              eager_satisfactory=True, reconsider_after=0, max_evaluations=384,
                              satisfactory_fn=lambda p, m: pixel_quality(arr, m[3])['passed'])
        if recovered is not None:
            recovered['evaluations'] += result['evaluations']
            result = recovered
            quality = pixel_quality(arr, result['rendered'])
    if not draft and (not quality or not quality['passed']):
        return None
    result['quality'] = quality
    return result
