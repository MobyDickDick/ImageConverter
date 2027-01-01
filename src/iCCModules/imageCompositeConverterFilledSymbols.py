"""Register analytic filled symbols using description constraints and pixels."""
from __future__ import annotations

import cv2
import numpy as np
from src.iCCModules.imageCompositeConverterSearchPortfolio import explore_parameters, progress, settings
from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search,pixel_quality
from src.iCCModules.imageCompositeConverterSearchScheduler import drain


def _hex(bgr):
    return '#' + ''.join(f'{int(v):02x}' for v in np.clip(np.rint(bgr[::-1]), 0, 255))


def _register(parameters, geometry_count, build, valid, image, render_fn, error_fn, source,
              *, preserve_initial_error=False, loss_fn=None, initial_error_bound=None, satisfactory_fn=None,
              refinement_steps=(1., .5, .25, .125), allow_portfolio=True, reconsider_after=None,
              max_evaluations=None, initial_candidates=(), eager_satisfactory=False, early_stop_fn=None,
              coordinate_sweeps=2, seeded_order=True, avoid_candidate=None, stall_seconds=None, finalization_renders=0,
              geometry_first=False):
    return drain(_register_steps(parameters, geometry_count, build, valid, image, render_fn, error_fn, source,
        preserve_initial_error=preserve_initial_error, loss_fn=loss_fn,
        initial_error_bound=initial_error_bound, satisfactory_fn=satisfactory_fn,
        refinement_steps=refinement_steps, allow_portfolio=allow_portfolio, reconsider_after=reconsider_after,
        max_evaluations=max_evaluations, initial_candidates=initial_candidates,
        eager_satisfactory=eager_satisfactory, early_stop_fn=early_stop_fn,
        coordinate_sweeps=coordinate_sweeps, seeded_order=seeded_order, avoid_candidate=avoid_candidate,
        geometry_first=geometry_first,
        stall_seconds=stall_seconds, finalization_renders=finalization_renders))


def _register_steps(parameters, geometry_count, build, valid, image, render_fn, error_fn, source,
              *, preserve_initial_error=False, loss_fn=None, initial_error_bound=None, satisfactory_fn=None,
              refinement_steps=(1., .5, .25, .125), initial_candidates=(), eager_satisfactory=False,
              allow_portfolio=True, reconsider_after=None, max_evaluations=None,
              on_candidate=None, early_stop_fn=None,standalone_satisfactory=False,
              coordinate_sweeps=2, seeded_order=True, avoid_candidate=None, stall_seconds=None, finalization_renders=0,
              geometry_first=False):
    """Bounded coordinate descent; optionally retain the best admissible iterate.

    A custom search loss does not override the caller's initial error bound.
    A caller that refines the seed before search may supply the measured error
    of its original rendered seed as ``initial_error_bound``.
    Contours and reference vectors are never emitted.
    Intermediate stages can disable the portfolio: their masked objective
    cannot satisfy the complete scene's quality contract yet.
    ``on_candidate`` observes newly measured finite candidates without changing
    the registration objective; a model comparison can retain its own checks.
    Model adapters may preserve their analytic coordinate schedule with one
    sweep and fixed order, then compare seeded starts in the remaining budget.
    Existing callers keep two sweeps and their seeded ordering.
    Models may reserve renders for final checks within the original image
    allowance; the default leaves existing registration budgets unchanged.
    """
    if type(finalization_renders) is not int or finalization_renders < 0:
        raise ValueError('Nonnegative finalization render reserve required')
    if type(coordinate_sweeps) is not int or coordinate_sweeps < 1:
        raise ValueError('Positive coordinate sweep count required')
    if stall_seconds is not None and (not np.isfinite(stall_seconds) or stall_seconds <= 0):
        raise ValueError('Positive registration stagnation window required')
    height, width = image.shape[:2]
    evaluations = 0
    if max_evaluations is not None and max_evaluations < 1:
        return None
    render_cache = {}
    session = current_search()
    # Local/masked losses keep their declared scope. Full-image native models
    # must optimise source-line retention as well as whole-canvas pixels;
    # otherwise a small contour can disappear before the final structure gate.
    from src.iCCModules.imageCompositeConverterLineEvidence import line_evidence
    source_lines = line_evidence(image) if loss_fn is None else None
    if session and reconsider_after is None:
        reconsider_after = session.policy.patience
    registration_seconds = 0.
    if session:
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import raster_identity
        raster_key = raster_identity(image)
    stop_reason = None
    progress_error, progress_evaluation = float('inf'), 0
    objective_anchor, last_objective_progress = float('inf'), 0.
    # A local wall-clock slice may end halfway through the same deterministic
    # coordinate prefix on a slower runner. Give improving registrations a
    # bounded work quantum first; global image time/render limits still win.
    reconsideration_min_evaluations = 1+4*len(parameters)
    progress(source, event='registration_started', evaluations=0)

    def reconsider():
        if (session and session.is_reference(image) and render_cache
                and ((session.validated and session.render_budget-session.renderings<=12)
                or (finalization_renders and session.render_budget-session.renderings<=finalization_renders)
                or min(session.limit,session.policy.max_seconds)-session.elapsed<=.5)):
            # Every measured candidate still needs its final full-scene check.
            # Reserve time within the existing deadline, without a fresh budget.
            return 'validated_finalization_reserve' if session.validated else 'finalization_reserve'
        if session and session.minimum_pending and semantic_incumbent is not None:
            return None
        if session and stall_seconds is not None:
            # This model has opted into progress-based fairness. A meaningful
            # gain in its own objective buys another local work window, never
            # extra global image time, renders or a full-scene certificate.
            enough_work = evaluations >= min(reconsider_after or reconsideration_min_evaluations,
                                             reconsideration_min_evaluations)
            if enough_work and registration_seconds-last_objective_progress >= stall_seconds:
                return 'structure_stagnation'
            return None
        # A construction cannot monopolize the image deadline while making
        # tiny gains. Leave time for another topology and independent objects.
        if (session and reconsider_after and
                registration_seconds >= min(2., session.policy.seconds*.15)
                and evaluations >= min(reconsider_after, reconsideration_min_evaluations)):
            return 'structure_reconsideration'
        if (reconsider_after
                and (evaluations-progress_evaluation >= reconsider_after or evaluations >= reconsider_after*3)
                and not (pixel_quality(image, best[3])['passed'] and
                         (satisfactory_fn is None or satisfactory_fn(parameters, best)))):
            return 'structure_reconsideration'
        return None

    def measure(p):
        nonlocal evaluations, progress_error, progress_evaluation, registration_seconds
        nonlocal objective_anchor, last_objective_progress
        if not valid(p):
            return None
        svg = build(p)
        if svg in render_cache:
            return render_cache[svg]
        # Always remeasure the original registration. Historical failed regions
        # may avoid later proposals, but never supply a loss, raster or winner.
        if render_cache and avoid_candidate is not None and avoid_candidate(p):
            render_cache[svg] = None
            return None
        if max_evaluations is not None and evaluations >= max_evaluations:
            return None
        measured_started = session.elapsed if session else 0.
        shared_key = (raster_key, svg) if session else None
        rendered_new = not session or shared_key not in session.registration_rasters
        if not rendered_new:
            raster = session.registration_rasters[shared_key]
        else:
            evaluations += 1
            if session:
                raster, rendered_new = session.render_candidate(image, svg, render_fn, width, height)
                if not rendered_new:
                    evaluations -= 1
            else:
                raster = render_fn(svg, width, height)
            if session:
                if len(session.registration_rasters) >= 256:
                    session.registration_rasters.pop(next(iter(session.registration_rasters)))
                session.registration_rasters[shared_key] = raster
                session.evaluations += int(rendered_new)
        if raster is None:
            render_cache[svg] = None
            if session:
                registration_seconds += session.elapsed-measured_started
            return None
        error = float(error_fn(image, raster))
        loss = float(loss_fn(image, raster) if loss_fn else
                     np.mean((image.astype(float)-np.asarray(raster, dtype=float))**2))
        if source_lines is not None:
            loss += .1*255**2*source_lines.measure(raster)['violation']
        if rendered_new and evaluations % 64 == 0 and np.isfinite(error):
            progress(source, event='registering', evaluations=evaluations, current_error=error)
        measured = (loss, error, svg, raster) if np.isfinite(error) and np.isfinite(loss) else None
        if session and stall_seconds is not None and measured is not None:
            gain = max(1e-9,abs(objective_anchor)*session.policy.relative_gain) if np.isfinite(objective_anchor) else 0.
            if not np.isfinite(objective_anchor) or objective_anchor-loss >= gain:
                objective_anchor = loss
                last_objective_progress = registration_seconds+session.elapsed-measured_started
                progress(source,event='registration_objective_progress',evaluations=evaluations,
                         objective_loss=loss,registration_seconds=last_objective_progress,
                         stall_seconds=stall_seconds)
        if session and measured is not None:
            session.measured(svg, error, source=source)
        if reconsider_after and measured is not None:
            gain = max(1e-9, abs(progress_error)*.01) if np.isfinite(progress_error) else 0.
            if error < progress_error-gain:
                progress_error, progress_evaluation = error, evaluations
        if session and len(render_cache) >= 256:
            render_cache.clear()
        render_cache[svg] = measured
        if measured is not None and on_candidate is not None:
            on_candidate(p.copy(), measured)
        if session:
            registration_seconds += session.elapsed-measured_started
        return measured

    parameters = np.asarray(parameters, dtype=float)
    registration_contract = dict(model=source, validation_scope='intermediate_until_model_validation',
        parameter_roles=['geometry' if i < geometry_count else 'paint' for i in range(len(parameters))],
        coordinate_steps=[1. if i < geometry_count else 4. for i in range(len(parameters))],
        model_domain=getattr(valid, '__qualname__', 'model_validity_callback'),
        portfolio_enabled=bool(allow_portfolio), masked_loss=loss_fn is not None,
        reconsideration_min_evaluations=min(reconsider_after, reconsideration_min_evaluations)
            if reconsider_after else 0)
    if stall_seconds is not None:
        registration_contract['stall_seconds'] = stall_seconds
    if session:
        session.record(event='registration_contract', **registration_contract)
    if session and session.reason():
        progress(source,event='registration_skipped',stop_reason=session.reason())
        return None
    best = measure(parameters)
    if best is None:
        return None
    initial_error = best[1] if initial_error_bound is None else float(initial_error_bound)
    if not np.isfinite(initial_error) or initial_error < 0:
        return None
    accepted = (parameters.copy(), best)
    from src.iCCModules.imageCompositeConverterSearchPortfolio import proposal_rng
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity
    # Disabling late portfolio workers does not disable the selected seed.
    # Intermediate/masked fits still retain their own objective and checks.
    rng = proposal_rng('registration_order', [source, candidate_identity(best[2]), parameters.tolist()])
    coordinate_order = list(range(len(parameters)))
    signs = [-1., 1.]
    if rng is not None and seeded_order:
        rng.shuffle(coordinate_order)
        rng.shuffle(signs)
    if geometry_first:
        # Analytic scenes already measure paint from the source. Refine their
        # uncertain boundaries first, preserving the seeded order within groups.
        coordinate_order.sort(key=lambda index: index >= geometry_count)
    satisfactory_cache = {}
    checkpoint_cache = {}
    semantic_incumbent = None

    def satisfactory(p, measured):
        nonlocal semantic_incumbent, registration_seconds
        if satisfactory_fn is None or measured[1] > initial_error+1e-9:
            return False
        if session is None:
            return bool(standalone_satisfactory and pixel_quality(image,measured[3])['passed']
                        and satisfactory_fn(p,measured))
        if session.reason():
            return False
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import preferred_quality
        checked_started = session.elapsed
        if measured[2] not in satisfactory_cache:
            quality = pixel_quality(image,measured[3])
            passed = bool(quality and quality['passed'] and satisfactory_fn(p,measured))
            satisfactory_cache[measured[2]] = (passed, preferred_quality(quality))
        passed, preferred = satisfactory_cache[measured[2]]
        if passed and session.is_reference(image):
            if measured[2] not in checkpoint_cache:
                from src.iCCModules.imageCompositeConverterDescriptionLanguage import DescriptionRejected
                from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
                try:
                    checkpoint_cache[measured[2]] = validated_result(dict(
                        svg=measured[2], rendered=measured[3], error=measured[1],
                        source=source, parameters=p.tolist()), image)
                except DescriptionRejected:
                    checkpoint_cache[measured[2]] = False
            passed = checkpoint_cache[measured[2]]
            satisfactory_cache[measured[2]] = passed, preferred
        if passed and (semantic_incumbent is None or measured[1] < semantic_incumbent[1][1]-1e-9):
            semantic_incumbent = p.copy(), measured
        registration_seconds += session.elapsed-checked_started
        # A minimum exploration time is no reason to keep changing a result
        # that already passes the caller's semantics and the pixel gates.
        finalization_due = (session.render_budget-session.renderings<=12
            or min(session.limit,session.policy.max_seconds)-session.elapsed<=.5)
        return (passed and (not session.minimum_pending or preferred or finalization_due)
                and (early_stop_fn is None or early_stop_fn(p, measured)))

    # Raster-derived alternate seeds share this registration's cache, counters,
    # error bound and image deadline; yield between them for the fair scheduler.
    if eager_satisfactory and satisfactory(parameters, best):
        stop_reason = 'satisfactory'
    for candidate in (() if stop_reason else initial_candidates):
        if session and session.reason():
            stop_reason = session.reason()
            break
        candidate = np.asarray(candidate, dtype=float)
        measured = measure(candidate)
        checked = bool(eager_satisfactory and measured is not None and satisfactory(candidate, measured))
        if measured is not None and (checked or measured[0] < best[0]-1e-9):
            parameters, best = candidate, measured
            if best[1] <= initial_error+1e-9:
                accepted = (parameters.copy(), best)
        yield best[0] if best[1] <= initial_error+1e-9 else None
        if checked:
            stop_reason = 'satisfactory'
            break
    if satisfactory(parameters,best):
        stop_reason = 'satisfactory'
    yield best[0] if best[1] <= initial_error+1e-9 else None
    coordinate_groups = ([
        [index for index in coordinate_order if index < geometry_count],
        [index for index in coordinate_order if index >= geometry_count],
    ] if geometry_first else [coordinate_order])
    for step, active_coordinates in ((step, group) for group in coordinate_groups
                                     if group for step in refinement_steps):
        if stop_reason:
            break
        for _ in range(coordinate_sweeps):
            if stop_reason:
                break
            improved = False
            for index in active_coordinates:
                if stop_reason:
                    break
                for sign in signs:
                    if max_evaluations is not None and evaluations >= max_evaluations:
                        stop_reason = 'render_limit'
                        break
                    if session:
                        stop_reason = session.reason() or reconsider()
                        if (not stop_reason and (semantic_incumbent is not None or session.validated)
                                and (session.render_budget-session.renderings<=12
                                     or min(session.limit,session.policy.max_seconds)-session.elapsed<=.5)):
                            # Keep room to recheck and publish the already
                            # validated winner after this registration returns.
                            stop_reason = 'validated_finalization_reserve'
                        if not stop_reason and session.finish_model_searches and not session.minimum_pending:
                            stop_reason = 'candidate_comparison'
                        if stop_reason:
                            break
                    candidate = parameters.copy()
                    candidate[index] += sign*step*(4 if index >= geometry_count else 1)
                    measured = measure(candidate)
                    checked = bool(eager_satisfactory and measured is not None and satisfactory(candidate, measured))
                    if measured is not None and (checked or measured[0] < best[0]-1e-9):
                        parameters, best, improved = candidate, measured, True
                        if best[1] <= initial_error+1e-9:
                            accepted = (parameters.copy(), best)
                        if checked:
                            stop_reason = 'satisfactory'
                    yield best[0] if best[1] <= initial_error+1e-9 else None
            if satisfactory(parameters,best):
                stop_reason = 'satisfactory'
            if not improved:
                break
    if preserve_initial_error:
        parameters, best = accepted
    search = None
    # Keep already accurate incumbent fits byte-identical. Alternative searches
    # address poor fits, rather than introducing random changes to good output.
    if allow_portfolio and not stop_reason and settings() and settings()['mode'] == 'portfolio':
        from src.iCCModules.imageCompositeConverterPrimitiveScene import _local_quality
        quality = (pixel_quality(image,best[3]) if session else
                   _local_quality(np.asarray(image, dtype=np.uint8), np.asarray(best[3], dtype=np.uint8)))
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import preferred_quality
        needs_semantics = satisfactory_fn is not None and not satisfactory_cache.get(best[2], (False, False))[0]
        if quality is None or not quality['passed'] or (session and session.minimum_pending
                and (not preferred_quality(quality) or needs_semantics)):
            rendered_before_search = evaluations
            if session and settings().get('adaptive'):
                from src.iCCModules.imageCompositeConverterSearchBots import explore_bots_steps
                parameters, best, search = yield from explore_bots_steps(
                    parameters, geometry_count, measure, best, source=source, image=image,
                    satisfactory_fn=satisfactory, session=session, config=settings(), emit=progress,
                    reconsider=reconsider)
            else:
                parameters, best, search = explore_parameters(parameters, geometry_count, measure, best,
                                                             source=source, image=image,satisfactory_fn=satisfactory)
            search['additional_renderings'] = evaluations-rendered_before_search
    # Longer exploration must not discard an already valid font/object fit in
    # favor of a lower pixel error that fails the model's semantic checks.
    if semantic_incumbent is not None and not satisfactory_cache.get(best[2], (False, False))[0]:
        parameters, best = semantic_incumbent
    if best[1] > initial_error+1e-9:
        return None
    progress(source, event='registration_finished', evaluations=evaluations, best_error=best[1],
             quality=pixel_quality(image, best[3]), registration_seconds=registration_seconds,
             stop_reason=stop_reason or (search or {}).get('stop_reason','schedule_exhausted'),
             reconsideration_min_evaluations=registration_contract['reconsideration_min_evaluations'])
    control = dict(stop_reason=stop_reason or (search or {}).get('stop_reason','schedule_exhausted'),
                   **session.report()) if session else None
    return {'svg': best[2], 'rendered': best[3], 'error': best[1],
            'registration_contract': registration_contract,
            'initial_error': initial_error, 'parameters': parameters.tolist(),
            'evaluations': evaluations, 'source': source, **({'search': search} if search else {}),
            **({'search_control':control} if control else {})}


def _image(width, height, image):
    arr = np.asarray(image)
    if arr.shape != (height, width, 3) or min(width, height) < 12:
        return None
    pixels = arr.astype(float)
    return pixels if np.isfinite(pixels).all() else None


def fit_disk_bar(width, height, *, description, image, render_fn, error_fn):
    text = str(description or '').casefold()
    if not all(token in text for token in ('kreis', 'balken', 'waagerecht', 'abgerundet', 'vertikal', 'verlauf')):
        return None
    if any(token in text for token in ('senkrechter balken', 'ohne balken', 'zwei', 'zusätzlich',
                                      'dreieck', 'griff', 'beschrift')):
        return None
    pixels = _image(width, height, image)
    if pixels is None:
        return None
    mask = (np.min(pixels, axis=2) < 235).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    if count < 2:
        return None
    index = 1+int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    x, y, w, h, area = stats[index]
    if sum(stats[i, cv2.CC_STAT_AREA] for i in range(1, count) if i != index) > max(3, area*.005):
        return None
    mask = (labels == index).astype(np.uint8)
    if not (.85 < w/h < 1.18 and area > .65*w*h):
        return None
    contour = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0][0][:, 0].astype(float)+.5
    coefficients = np.linalg.lstsq(np.c_[2*contour, np.ones(len(contour))],
                                   np.sum(contour**2, axis=1), rcond=None)[0]
    cx, cy = coefficients[:2]
    radius = float(np.sqrt(max(0., coefficients[2]+cx*cx+cy*cy)))
    if radius < 5 or np.mean(np.abs(np.linalg.norm(contour-[cx, cy], axis=1)-radius)) > max(.7, radius*.04):
        return None
    yy, xx = np.indices((height, width), dtype=float)
    distance = np.hypot(xx+.5-cx, yy+.5-cy)
    t = (yy+.5-(cy-radius))/(2*radius)
    # Exposed upper/lower disk regions establish the background color field.
    exposed = (distance < radius*.78) & (np.abs(yy+.5-cy) > radius*.28)
    if exposed.sum() < 12:
        return None
    weights = np.c_[1-t[exposed], t[exposed]]
    colors = np.linalg.lstsq(weights, pixels[exposed], rcond=None)[0]
    if colors[0].mean() <= colors[1].mean()+5:
        return None
    field = (1-t[..., None])*colors[0]+t[..., None]*colors[1]
    contrast = np.mean(field-pixels, axis=2)
    bar_mask = ((contrast > 35) & (distance < radius*.8)).astype(np.uint8)
    # A pale highlight can split an antialiased rounded end from its body.
    # Close only one-pixel gaps; the capsule residual still checks shape.
    bar_mask = cv2.morphologyEx(bar_mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    count, bar_labels, bar_stats, _ = cv2.connectedComponentsWithStats(bar_mask)
    if count < 2:
        return None
    index = 1+int(np.argmax(bar_stats[1:, cv2.CC_STAT_AREA]))
    bx, by, bw, bh, bar_area = bar_stats[index]
    if sum(bar_stats[i, cv2.CC_STAT_AREA] for i in range(1, count) if i != index) > max(2, bar_area*.01):
        return None
    bar_mask = (bar_labels == index).astype(np.uint8)
    if not (bw > 2*bh >= 6 and abs(by+bh/2-cy) < radius*.12
            and abs(bx+bw/2-cx) < radius*.12 and bar_area > bw*bh*.75):
        return None
    widths = bar_mask[by:by+bh, bx:bx+bw].sum(axis=1)
    if max(widths[0], widths[-1]) > widths[bh//2]-max(1., bh*.1):
        return None
    core = cv2.erode(bar_mask, np.ones((3, 3), np.uint8)).astype(bool)
    if not core.any():
        return None
    bar_color = np.median(pixels[core], axis=0)
    if np.percentile(np.max(np.abs(pixels[core]-bar_color), axis=1), 95) > 25:
        return None
    # Require one uniform capsule and a clean disk, rather than erasing marks.
    outside_bar = (distance < radius*.8) & (np.abs(yy+.5-cy) > bh*.8)
    if np.percentile(np.max(np.abs(pixels[outside_bar]-field[outside_bar]), axis=1), 95) > 25:
        return None
    bar_contour = cv2.findContours(bar_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0][0][:, 0].astype(float)+.5
    center_x, center_y = bx+bw/2, by+bh/2
    segment_half = (bw-bh)/2
    dx = np.maximum(np.abs(bar_contour[:, 0]-center_x)-segment_half, 0)
    residual = np.abs(np.hypot(dx, bar_contour[:, 1]-center_y)-bh/2)
    if residual.mean() > max(.8, bh*.12):
        return None
    rim = pixels[(distance > radius*.94) & (distance < radius*1.01)]
    rim_color = np.median(rim, axis=0)
    edge_region = (cv2.dilate(bar_mask, np.ones((3, 3), np.uint8))-bar_mask).astype(bool)
    edge_pixels = pixels[edge_region]
    if not len(edge_pixels):
        return None
    # Bright outline evidence, excluding the darker background color field.
    edge_pixels = edge_pixels[edge_pixels.mean(axis=1) >= np.percentile(edge_pixels.mean(axis=1), 70)]
    outline_color = np.median(edge_pixels, axis=0)
    # Geometry first, then two disk colors, rim, bar and its pale outline.
    p = np.r_[cx, cy, radius-.3, 1., bx, by, bw, bh, .8,
              colors.ravel(), rim_color, bar_color, outline_color]

    def build(p):
        cx, cy, r, sw, x, y, w, h, outline = p[:9]
        top, bottom, rim, bar, edge = p[9:].reshape(-1, 3)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                f'<defs><linearGradient id="disk_color" x1="0" y1="0" x2="0" y2="1">'
                f'<stop offset="0" stop-color="{_hex(top)}"/><stop offset="1" stop-color="{_hex(bottom)}"/>'
                '</linearGradient></defs>'
                f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
                f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="{r:.4f}" fill="url(#disk_color)" stroke="{_hex(rim)}" stroke-width="{sw:.4f}"/>'
                f'<rect x="{x:.4f}" y="{y:.4f}" width="{w:.4f}" height="{h:.4f}" rx="{h/2:.4f}" fill="{_hex(bar)}" stroke="{_hex(edge)}" stroke-width="{outline:.4f}"/></svg>\n')

    def valid(p):
        cx, cy, r, sw, x, y, w, h, outline = p[:9]
        return (r > 4 and .1 <= sw <= 3 and .1 <= outline <= 2.5 and w > 2*h >= 4
                and 0 <= cx-r-sw/2 and cx+r+sw/2 <= width
                and 0 <= cy-r-sw/2 and cy+r+sw/2 <= height
                and abs(x+w/2-cx) < r*.12 and abs(y+h/2-cy) < r*.12
                and all((px-cx)**2+(py-cy)**2 < (r-sw)**2 for px in (x, x+w) for py in (y, y+h)))

    return _register(p, 9, build, valid, image, render_fn, error_fn, 'raster_disk_bar_v1',
                     preserve_initial_error=True)


def fit_solid_arrow(width, height, *, description, image, render_fn, error_fn):
    text = str(description or '').casefold()
    if not all(token in text for token in ('pfeil', 'schaft', 'dreieck', 'ohne lücke', 'nach unten')):
        return None
    if any(token in text for token in ('kreis', 'verlauf', 'nach oben', 'zwei', 'zusätzlich', 'beschrift')):
        return None
    pixels = _image(width, height, image)
    if pixels is None:
        return None
    mask = (np.min(pixels, axis=2) < 190).astype(np.uint8)
    count, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    if count != 2:
        return None
    x, y, w, h, _ = stats[1]
    rows = np.arange(y, y+h)
    left = np.array([np.flatnonzero(mask[row])[0] for row in rows], dtype=float)
    right = np.array([np.flatnonzero(mask[row])[-1]+1 for row in rows], dtype=float)
    shoulder = int(np.argmax(right-left))
    if shoulder < 3 or h-shoulder < 4:
        return None
    stem_left, stem_right = np.median(left[:shoulder]), np.median(right[:shoulder])
    if max(np.max(np.abs(left[:shoulder]-stem_left)), np.max(np.abs(right[:shoulder]-stem_right))) > 1:
        return None
    indices = np.arange(shoulder+1, h-1)
    lfit, rfit = (np.polyfit(rows[indices]+.5, edge[indices], 1) for edge in (left, right))
    if not (lfit[0] > .1 and rfit[0] < -.1):
        return None
    if max(np.mean(np.abs(np.polyval(lfit, rows[indices]+.5)-left[indices])),
           np.mean(np.abs(np.polyval(rfit, rows[indices]+.5)-right[indices]))) > .8:
        return None
    tip_y = (rfit[1]-lfit[1])/(lfit[0]-rfit[0])
    cx = (stem_left+stem_right)/2
    sy = float(rows[shoulder])
    hw = (np.polyval(rfit, sy)-np.polyval(lfit, sy))/2
    core = cv2.erode(mask, np.ones((3, 3), np.uint8)).astype(bool)
    if not core.any():
        return None
    fill = np.median(pixels[core], axis=0)
    if np.percentile(np.max(np.abs(pixels[core]-fill), axis=1), 95) > 25:
        return None
    p = np.r_[cx, float(y), (stem_right-stem_left)/2, sy, hw, min(height-.2, tip_y), .3, fill, fill]

    def build(p):
        cx, top, half, sy, hw, tip, sw = p[:7]
        points = [(cx-half, top), (cx+half, top), (cx+half, sy), (cx+hw, sy),
                  (cx, tip), (cx-hw, sy), (cx-half, sy)]
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
                f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
                '<polygon points="'+' '.join(f'{x:.4f},{y:.4f}' for x, y in points)+
                f'" fill="{_hex(p[7:10])}" stroke="{_hex(p[10:13])}" stroke-width="{sw:.4f}"/></svg>\n')

    def valid(p):
        cx, top, half, sy, hw, tip, sw = p[:7]
        return (1 < half < hw and 0 <= sw <= 2 and 0 <= top < sy < tip <= height
                and 0 <= cx-hw and cx+hw <= width)

    return _register(p, 7, build, valid, image, render_fn, error_fn, 'raster_solid_arrow_v1')
