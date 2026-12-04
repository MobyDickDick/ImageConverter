"""A single unoutlined rectangle with a bounded, continuous axial paint model.

Two endpoint colors are tried before a four-stop model with two free knots.
The model size is independent of raster resolution. No bands, traced paths,
catalog identities or reference vectors are used.
"""
from __future__ import annotations

from itertools import combinations
import re

import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search, pixel_quality
from src.iCCModules.imageCompositeConverterFilledSymbols import _hex, _register_steps
from src.iCCModules.imageCompositeConverterAxialPanelSearch import AxialPanelAdapter
from src.iCCModules.imageCompositeConverterSearchScheduler import drain


def panel_contract(description):
    text = str(description or '').casefold().strip()
    extent = r'(?:geringfügig|etwas|ein wenig|leicht)'
    text = re.sub(r'\s+(?:das (?:gesamte )?motiv|die (?:gesamte )?darstellung) ist '+extent+
                  r' (?:grösser|kleiner) dargestellt und '+extent+
                  r' nach (?:links|rechts) und (?:oben|unten) (?:versetzt|verschoben)\.$', '', text)
    shape = r'ein einzelnes (?:(waagerechtes|senkrechtes), (?:sehr )?flaches )?rechteck ohne kontur\. '
    color = r'(rosa|blaue|grüne|graue|rote|violette|orange)'
    match = re.fullmatch(shape+r'die '+color+r' füllung hat einen (vertikalen|horizontalen) farbverlauf(?:: (.*))?\.', text)
    if not match:
        return None
    orientation, paint, axis, details = match.groups()
    # Descriptive light/dark zones are optional, but unknown objects, extra
    # relations or negations cannot silently disappear in this simple model.
    if details is not None and not re.fullmatch(
        r'oben gedämpftes rosa, darunter ein hellerer rosafarbener glanz, '
        r'im unteren bereich dunkleres altrosa und am unteren rand wieder ein kräftigeres rosa', details):
        return None
    return dict(axis=1 if axis == 'vertikalen' else 0, orientation=orientation,
                paint=paint, zones=details is not None)


def _palette_matches(pixels, paint):
    b, g, r = np.median(pixels.reshape(-1, 3), axis=0)
    return {
        'rosa': r > g+20 and r > b+15 and g > 70 and b > 70,
        'rote': r > g+30 and r > b+30,
        'blaue': b > r+20 and b > g+10,
        'grüne': g > r+15 and g > b+10,
        'graue': max(b, g, r)-min(b, g, r) < 12,
        'violette': b > g+15 and r > g+15,
        'orange': r > g+20 and g > b+20,
    }[paint]


def _zones_match(profile):
    """Require the claimed upper highlight, lower shadow and pink recovery.

    At five rows the highlight may be clipped into the first row. At larger
    resolutions it must have a separately observed interior maximum.
    """
    light = profile.mean(axis=1)
    if len(light) < 4 or light[:max(2, len(light)//2)].max() < light[len(light)//2:].min()+8:
        return False
    if len(light) >= 8 and light[:len(light)//2].max() < light[0]+1:
        return False
    # A fractional bottom edge mixes pigment with white. Compare chroma in
    # pigment coordinates: white coverage scales both this numerator and the
    # strongest channel deficit equally. A pale antialiased edge must neither
    # hide a real pink recovery nor manufacture one from an unchanged color.
    saturation = 255*(profile[:, 2]-(profile[:, 0]+profile[:, 1])/2)/np.maximum(
        1., np.max(255-profile, axis=1))
    return saturation[-1] >= saturation[-2]+.5


def fit_axial_panel(width, height, *, description, image, render_fn, error_fn):
    contract = panel_contract(description)
    arr = np.asarray(image)
    if (contract is None or arr.shape != (height, width, 3) or min(width, height) < 4
            or not np.isfinite(arr).all()):
        return None
    axis = contract['axis']
    pixels = arr.astype(float)
    mask = np.max(255-pixels, axis=2) > 20
    yy, xx = np.nonzero(mask)
    if len(xx) < 16:
        return None
    x0, x1, y0, y1 = int(xx.min()), int(xx.max())+1, int(yy.min()), int(yy.max())+1
    if min(x1-x0, y1-y0) < 4 or mask[y0:y1, x0:x1].mean() < .94:
        return None
    if contract['orientation'] == 'waagerechtes' and x1-x0 < 3*(y1-y0):
        return None
    if contract['orientation'] == 'senkrechtes' and y1-y0 < 3*(x1-x0):
        return None
    core = pixels[y0:y1, x0:x1]
    if not _palette_matches(core, contract['paint']):
        return None
    # Orthogonal variation means a mark, outline, multiple objects or a second
    # paint axis. Reject it before searching a plain rectangle hypothesis.
    profile = np.median(core, axis=axis)
    expanded = profile[:, None, :] if axis else profile[None, :, :]
    interior = abs(core-expanded)
    # Every interior sample belongs to the same axial paint. A percentile can
    # hide a small extra object even though most of the rectangle is clean.
    if np.max(interior[1:-1, 1:-1]) > 5 or np.ptp(profile, axis=0).max() < 8:
        return None
    if contract['zones']:
        if axis != 1 or not _zones_match(profile):
            return None

    # Side coverage can be inferred independently of the gradient along the
    # other axis, using all color channels and profile rows together.
    orthogonal = pixels[y0:y1, :] if axis else pixels[:, x0:x1].transpose(1, 0, 2)
    reference = 255-profile
    coverage = np.einsum('ijk,ik->j', 255-orthogonal, reference) / max(1., np.sum(reference**2))
    left, right = (x0, x1) if axis else (y0, y1)
    a = left+1-min(1., max(0., coverage[left]))
    b = right-1+min(1., max(0., coverage[right-1]))
    if axis:
        x0, x1 = a, b
    else:
        y0, y1 = a, b
    t = (np.arange(len(profile))+.5)/len(profile)
    session = current_search()
    evaluations, attempts = 0, []
    candidates = []
    # A fixed model cap includes analytic probes and subsequent registration.
    # The image's existing deadline/render budget can only reduce this cap.
    render_limit = 512

    def build(bounds, knots, colors):
        x0, y0, x1, y1 = bounds
        low, high = (y0, y1) if axis else (x0, x1)
        stops = ''.join(f'<stop offset="{offset:.8g}" stop-color="{_hex(rgb)}"/>'
                        for offset, rgb in zip(knots, colors))
        coords = f'x1="0" x2="0" y1="{low:.8g}" y2="{high:.8g}"' if axis else (
                 f'y1="0" y2="0" x1="{low:.8g}" x2="{high:.8g}"')
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                f'<defs><linearGradient id="axialPaint" gradientUnits="userSpaceOnUse" {coords}>{stops}</linearGradient></defs>'
                f'<rect x="{x0:.8g}" y="{y0:.8g}" width="{x1-x0:.8g}" height="{y1-y0:.8g}" '
                'fill="url(#axialPaint)" stroke="none"/></svg>')

    def semantic_pass(rendered):
        rendered_core = rendered[int(yy.min()):int(yy.max())+1, int(xx.min()):int(xx.max())+1]
        return bool(_palette_matches(rendered_core, contract['paint']) and
                    (not contract['zones'] or _zones_match(np.median(rendered_core, axis=axis))))

    def accepted(svg, rendered, error, bounds, knots, colors, adapter):
        return dict(svg=svg, rendered=rendered, error=error, initial_error=first_error,
                    source='axial_panel', evaluations=evaluations, hypotheses=attempts,
                    parameters=dict(bounds=list(map(float, bounds)),
                                    knots=knots.tolist(), colors=colors.tolist()),
                    search_adapter=adapter.report(),
                    **({'search_control': session.report()} if session else {}))

    first_error = None
    for count in (2, 4):
        if session and session.reason():
            break
        models = []
        pairs = [()] if count == 2 else combinations(np.linspace(.1, .9, 9), 2)
        for pair in pairs:
            knots = np.array([0., *pair, 1.])
            basis = np.column_stack([np.interp(t, knots, np.eye(count)[i]) for i in range(count)])
            colors = np.linalg.lstsq(basis, profile, rcond=None)[0]
            if np.any(colors < 0) or np.any(colors > 255):
                continue
            score = float(np.mean((basis @ colors-profile)**2))
            models.append((score, knots, colors))
        # Only the best distinct bounded paint hypotheses need actual renders.
        for _, knots, colors in sorted(models, key=lambda item: item[0])[:4]:
            if session and session.reason():
                break
            bounds = np.array([x0, y0, x1, y1], dtype=float)
            adapter = AxialPanelAdapter(width, height, contract, count)
            svg = build(bounds, knots, colors)
            if session:
                rendered, fresh = session.render_candidate(arr, svg, render_fn, width, height)
                session.evaluations += int(fresh)
                evaluations += int(fresh)
            else:
                rendered = render_fn(svg, width, height)
                evaluations += 1
            if rendered is None:
                continue
            error = float(error_fn(arr, rendered))
            if not np.isfinite(error):
                continue
            if session:
                session.measured(svg, error, source='axial_panel')
            if first_error is None:
                first_error = error
            quality = pixel_quality(arr, rendered)
            passed = bool(quality['passed'] and semantic_pass(rendered))
            attempts.append(dict(stops=count, error=error, passed=passed, phase='analytic'))
            if passed:
                return accepted(svg, rendered, error, bounds, knots, colors, adapter)
            candidates.append((error, adapter, adapter.pack(bounds, knots, colors)))

    # Preserve the fast, already satisfactory analytic path. Poor starts get
    # genuine geometry/knot/color alternatives through the common scheduler.
    # Keep each paint model's best start; do not spend the entire cap on one.
    for count in (4, 2):
        choices = [row for row in candidates if row[1].count == count]
        if not choices or (session and session.reason()) or evaluations >= render_limit:
            continue
        _, adapter, coordinates = min(choices, key=lambda row: row[0])
        winner = None

        def observe(p, measured):
            nonlocal winner
            _, error, svg, raster = measured
            if (semantic_pass(raster) and pixel_quality(arr, raster)['passed']
                    and (winner is None or error < winner[1][1])):
                winner = p.copy(), measured

        before = session.renderings if session else 0
        result = drain(_register_steps(coordinates, len(coordinates),
            lambda p: build(*adapter.unpack(p)), adapter.valid, arr, render_fn, error_fn,
            'axial_panel', refinement_steps=(1., .5, .25, .125),
            max_evaluations=min(256, render_limit-evaluations),
            initial_candidates=adapter.starts(coordinates, arr), on_candidate=observe,
            allow_portfolio=False, reconsider_after=0, coordinate_sweeps=1))
        evaluations += session.renderings-before if session else (result or {}).get('evaluations', 0)
        if winner is not None:
            p, (_, error, svg, raster) = winner
            bounds, knots, colors = adapter.unpack(p)
            attempts.append(dict(stops=count, error=error, passed=True, phase='shared_registration'))
            return accepted(svg, raster, error, bounds, knots, colors, adapter)
    return None
