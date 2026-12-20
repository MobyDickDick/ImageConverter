"""Compare admissible form models using their measured search history.

Each model keeps one resumable registration, including unsuccessful trials.
Quality and recent progress allocate bounded turns; every model gets a probe.
Optional family history changes model order; failed regions are input-bound.
"""
from __future__ import annotations

import math
import time

from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    candidate_identity, current_search, prepare_pixel_quality, preferred_quality, raster_identity,
    vector_quality_score,
)
from src.iCCModules.imageCompositeConverterFilledSymbols import _register_steps
from src.iCCModules.imageCompositeConverterSearchPortfolio import progress, settings


def compare_form_models(models, *, image, render_fn, error_fn, validate_fn,
                        source, render_budget=448, probe_renderings=24,
                        family=None, description=None):
    """Return the best semantically valid fit within one shared render budget.

    Probes and refinements resume the same iterator. Failed coordinates and
    rendered outputs remain remembered, so a new turn cannot restart the same
    neighbourhood. Foreground/edge agreement and measured progress determine
    the next turn, with recurring exploration for the remaining alternatives.
    """
    if render_budget < 1 or probe_renderings < 1:
        raise ValueError('Positive model render budgets required')
    if not models or len({model['name'] for model in models}) != len(models):
        raise ValueError('Models require unique names')
    session = current_search()
    start = time.monotonic()
    config = settings() or {}
    fixed = config.get('form_history') == 'fixed'
    memory = None
    if (not fixed and config.get('form_memory') and family and description is not None):
        from src.iCCModules.imageCompositeConverterFormMemory import FormMemory
        memory = FormMemory(config['form_memory'], family=family, image=image, description=description)
        models = memory.ordered(models)
    failures = {}
    attempts, states, jobs, rasters, qualities = [], {}, {}, {}, {}
    rendered = cache_hits = 0
    best = None
    best_quality = None
    stop = 'models_exhausted'
    turn = 0
    measure_quality = prepare_pixel_quality(image)

    # Slow native renders still need room to finalize a fully checked winner.
    # The reserve stays inside the original image deadline.
    finalization_due = False
    def expired():
        nonlocal finalization_due
        if session is None:
            return False
        if session.reason() is not None:
            return True
        if session.validated and best is not None:
            reserve = min(session.policy.seconds*.25, max(.5, 4*(time.monotonic()-start)/max(1,rendered)))
            finalization_due = min(session.limit,session.policy.max_seconds)-session.elapsed <= reserve
        return finalization_due

    def rank(result, quality):
        return (bool(quality['passed']), -result['error'])

    def make_job(model):
        name = model['name']
        state = states[name] = dict(best=None, quality=None, trials=0,
            rejected=0, initial_error=None, turns=0, last_turn=-1, gain=0., stale=0,
            exhausted=False, stop_reason=None, shape_anchor=None, error_anchor=None,
            initial_score=None, stale_trials=0,
            patience=max(8, 2*len(model['parameters'])+1))
        failures[name] = []

        def failed(parameters, raster):
            if memory is not None and len(failures[name]) < 512:
                from src.iCCModules.imageCompositeConverterFormMemory import thumbnail
                failures[name].append((parameters.tolist(), thumbnail(raster)))

        def observed(parameters, measured):
            nonlocal best, best_quality
            state['trials'] += 1
            state['stale_trials'] += 1
            loss, error, svg, raster = measured
            if state['initial_error'] is None:
                state['initial_error'] = error
            # Some adapters promise that refinement preserves the measured
            # analytic seed. Passing other gates cannot waive that promise.
            if model.get('preserve_initial_error') and error > state['initial_error']+1e-9:
                return
            if (state['best'] is not None and state['quality']['passed']
                    and error >= state['best']['error']):
                return
            # Semantics remain mandatory even for a pixel-perfect alternative.
            if not validate_fn(svg):
                state['rejected'] += 1
                failed(parameters, raster)
                return
            pixels_key = raster_identity(raster)
            if pixels_key not in qualities:
                qualities[pixels_key] = measure_quality(raster)
            quality = qualities[pixels_key]
            if quality is None or not math.isfinite(error):
                return
            if not quality['passed']:
                failed(parameters, raster)
            score = vector_quality_score(quality)
            if state['initial_score'] is None:
                state['initial_score'] = score
            anchor = state['shape_anchor']
            error_anchor = state['error_anchor']
            if (anchor is None or anchor-score >= max(1e-9, abs(anchor)*.01)
                    or error_anchor is None
                    or error_anchor-error >= max(1e-9, abs(error_anchor)*.01)):
                state['shape_anchor'] = min(anchor, score) if anchor is not None else score
                state['error_anchor'] = min(error_anchor, error) if error_anchor is not None else error
                state['stale_trials'] = 0
            result = dict(svg=svg, rendered=raster, error=error,
                initial_error=state['initial_error'], parameters=parameters.tolist(),
                source=source+'_'+name, model=name)
            if state['best'] is None or rank(result, quality) > rank(state['best'], state['quality']):
                state['best'], state['quality'] = result, quality
            if best is None or rank(result, quality) > rank(best, best_quality):
                best, best_quality = result, quality
                # Family validation alone cannot certify the complete scene.
                # Save only after the original description and vector gates pass.
                if quality['passed'] and session is not None and session.is_reference(image):
                    from src.iCCModules.imageCompositeConverterDescriptionLanguage import DescriptionRejected
                    from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
                    try:
                        validated_result(result,image)
                    except DescriptionRejected:
                        pass

        def counted(svg, width, height):
            nonlocal rendered, cache_hits
            key = candidate_identity(svg)
            if key in rasters:
                cache_hits += 1
                return rasters[key]
            rendered += 1
            raster = render_fn(svg, width, height)
            rasters[key] = raster
            return raster

        counted.search_renderer = getattr(render_fn, 'search_renderer',
            render_fn.__module__+'.'+render_fn.__qualname__)

        return _register_steps(model['parameters'], model['geometry_count'],
            model['build'], model['valid'], image, counted, error_fn, source+'_'+name,
            max_evaluations=render_budget, allow_portfolio=False, on_candidate=observed,
            loss_fn=model.get('loss_fn'),
            reconsider_after=0,
            avoid_candidate=(lambda p: memory.avoids(name, p, model['geometry_count'])) if memory else None)

    def attempt(name, phase, allowance):
        nonlocal turn
        state = states[name]
        before = rendered
        began = time.monotonic()
        previous = vector_quality_score(state['quality']) if state['quality'] else None
        previous_error = state['best']['error'] if state['best'] else None
        # Cache hits and invalid probes must not monopolize a scheduling turn.
        steps = 0
        while rendered-before < allowance and rendered < render_budget and not expired():
            try:
                next(jobs[name])
            except StopIteration:
                state['exhausted'] = True
                state['stop_reason'] = 'schedule_exhausted'
                break
            steps += 1
            if best_quality and preferred_quality(best_quality):
                break
            if state['stale_trials'] >= state['patience']:
                # One full coordinate sweep without shape or pixel progress
                # is evidence to change models, rather than repeat tiny steps.
                state['exhausted'] = True
                state['stop_reason'] = 'shape_stagnation'
                break
            if steps >= max(8, allowance*4):
                break
        quality = state['quality']
        score = vector_quality_score(quality) if quality else None
        if previous is None:
            previous = state['initial_score']
        gain = (max(0., previous-score)/max(abs(previous), 1e-9)
                if previous is not None and score is not None else 0.)
        if previous_error is None:
            previous_error = state['initial_error']
        pixel_gain = (max(0., previous_error-state['best']['error'])/max(abs(previous_error), 1e-9)
                      if previous_error is not None and state['best'] else 0.)
        gain = max(gain, pixel_gain)
        state['gain'] = gain
        state['stale'] = state['stale']+1 if previous is not None and gain < .01 else 0
        if quality and quality['passed'] and state['stale'] >= 2:
            state['exhausted'] = True
            state['stop_reason'] = 'quality_plateau'
        state['turns'] += 1
        state['last_turn'] = turn
        turn += 1
        record = dict(model=name, phase=phase, allocated_renderings=allowance, renderings=rendered-before,
            seconds=time.monotonic()-began, semantic_passed=state['best'] is not None,
            pixel_passed=bool(quality and quality['passed']),
            error=state['best']['error'] if state['best'] else None,
            quality_score=score, relative_gain=gain, stagnant_turns=state['stale'],
            remembered_trials=state['trials'], semantic_rejections=state['rejected'],
            stagnant_trials=state['stale_trials'],
            exhausted=state['exhausted'], stop_reason=state['stop_reason'])
        attempts.append(record)
        progress(source, event='form_model_attempt', **record)

    def choose(active):
        oldest = min(active, key=lambda name: states[name]['last_turn'])
        # Retain exploration even when one initially promising model stalls.
        if turn-states[oldest]['last_turn'] >= 2*len(active):
            return oldest
        def priority(name):
            state = states[name]
            quality = state['quality']
            score = vector_quality_score(quality) if quality else math.inf
            return (not bool(quality and quality['passed']),
                    score*(1+.25*state['stale'])/(1+4*state['gain']),
                    state['last_turn'])
        return min(active, key=priority)

    try:
        for model in models:
            name = model['name']
            jobs[name] = make_job(model)
        for index, model in enumerate(models):
            if expired() or rendered >= render_budget:
                break
            # Reserve a real probe for every remaining alternative, even when
            # the configured image budget is smaller than the usual probes.
            allowance = min(probe_renderings, max(1, (render_budget-rendered)//(len(models)-index)))
            attempt(model['name'], 'probe', allowance)
            if best_quality and preferred_quality(best_quality):
                stop = 'satisfactory'
                break
        else:
            while rendered < render_budget and not expired():
                active = [name for name, state in states.items() if not state['exhausted']]
                if not active:
                    break
                name = choose(active)
                state = states[name]
                # Reward measured progress; recheck plateaus in shorter turns
                # so another model can use the remaining shared budget.
                factor = 2 if state['gain'] >= .01 else .5 if state['stale'] else 1
                allowance = max(1, int(probe_renderings*factor))
                allowance = min(allowance, max(1, (render_budget-rendered)//len(active)))
                attempt(name, 'refine', min(allowance, render_budget-rendered))
                if best_quality and preferred_quality(best_quality):
                    stop = 'satisfactory'
                    break
    finally:
        for job in jobs.values():
            job.close()
    if stop != 'satisfactory':
        if expired():
            stop = 'validated_finalization_reserve' if finalization_due else session.reason()
        elif rendered >= render_budget:
            stop = 'render_limit'
    report = dict(attempts=attempts, selected_model=best['model'] if best else None,
        renderings=rendered, render_budget=render_budget, seconds=time.monotonic()-start,
        stop_reason=stop, satisfactory=bool(best_quality and best_quality['passed']),
        selection_policy='quality_progress_with_exploration',
        remembered_trials=sum(state['trials'] for state in states.values()),
        duplicate_renderings_avoided=cache_hits)
    if memory is not None:
        observations = {}
        for name, state in states.items():
            rows = [row for row in attempts if row['model'] == name]
            if not rows or not any(row['renderings'] for row in rows):
                continue
            observations[name] = dict(passed=bool(state['quality'] and state['quality']['passed']),
                preferred=preferred_quality(state['quality']),
                renderings=sum(row['renderings'] for row in rows),
                seconds=sum(row['seconds'] for row in rows))
        memory.save(observations, failures)
        report['history'] = memory.report()
    report['history_policy'] = 'fixed' if fixed else 'learned' if memory else 'disabled'
    report['model_order'] = [model['name'] for model in models]
    report['seconds'] = time.monotonic()-start
    progress(source, event='form_model_comparison_finished', **report)
    if best is not None:
        best['model_comparison'] = report
        best['evaluations'] = rendered
        if session:
            best['search_control'] = dict(stop_reason=stop, **session.report())
    return best
