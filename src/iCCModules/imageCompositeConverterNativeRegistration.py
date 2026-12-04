"""Model-owned native coordinates under the shared image search policy.

The model's measurement retains its topology/paint constraints and local loss.
This continuation never certifies a masked stage or changes an element list.
"""
from __future__ import annotations

from copy import deepcopy
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
import json
import math

import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search, pixel_quality, raster_identity
from src.iCCModules.imageCompositeConverterSearchPortfolio import proposal_rng

_SUPPORT = ContextVar('native_description_support', default=None)


@contextmanager
def support_probe():
    report = {'supported': None}
    token = _SUPPORT.set(report)
    try:
        yield report
    finally:
        _SUPPORT.reset(token)


def description_supported():
    """Call after a model's description/IR contract, before raster analysis."""
    report = _SUPPORT.get()
    if report is not None:
        report['supported'] = True


def native_renderer(function, image):
    """Account for SVG and geometry-IR probes, including analytic initializers."""
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import _RENDERING
    report = _SUPPORT.get()
    if report is not None and report['supported'] is None:
        report['supported'] = False
    if not callable(function):
        return function
    namespace = (getattr(function, 'search_renderer', None) or
                 getattr(function, '__module__', type(function).__module__)+'.'+
                 getattr(function, '__qualname__', type(function).__name__))

    @wraps(function)
    def render(payload, *args, **kwargs):
        session = current_search()
        if session is None or _RENDERING.get():
            return function(payload, *args, **kwargs)
        if isinstance(payload, str):
            key = payload
        else:
            # This is a cache key for native data, never an exportable SVG or
            # a full-scene validation proof.
            key = json.dumps(payload, sort_keys=True, separators=(',', ':'),
                             allow_nan=False, default=lambda value: value.tolist())
        h, w = image.shape[:2]
        raster, _ = session.render_candidate(image, key,
            lambda _key, _w, _h: function(payload, *args, **kwargs), w, h,
            renderer=namespace+(':svg' if isinstance(payload, str) else ':geometry_ir'))
        return raster
    render.search_renderer = namespace
    return render


def register_native(parameters, incumbent, measure, *, image, source, names, steps,
                    valid=None, proposals=128, satisfactory=None, objective='full_image'):
    """Continue poor analytic fits with distinct coupled native hypotheses.

    ``measure`` returns (loss, native_payload, raster, ...), after the model's
    own validity checks. Pixel quality only controls exploration; the caller
    must still apply every final model/part/description gate.
    """
    p = np.asarray(parameters, dtype=float).copy()
    as_list = isinstance(parameters, list)
    factors = np.asarray(steps, dtype=float)
    if (p.shape != factors.shape or len(names) != len(p) or not np.isfinite(p).all()
            or not np.isfinite(factors).all() or np.any(factors < 0)
            or type(proposals) is not int or proposals < 1):
        raise ValueError('Every native coordinate needs a declared name and step')
    if objective not in {'full_image', 'masked_part'} or (objective == 'masked_part' and satisfactory is None):
        raise ValueError('Masked native registration requires its own local stopping gate')
    session = current_search()
    report = dict(name=source+'_shared_native_v1', parameter_names=list(names),
                  parameter_steps=factors.tolist(), proposals=0, measured=0,
                  scope='intermediate', coupled_starts=0, stop_reason='analytic_only')
    report['objective_scope'] = objective
    if session is None or incumbent is None:
        return p.tolist() if as_list else p, incumbent, report
    report['seed'] = str(session.search_seed)
    best = deepcopy(incumbent)
    anchor = p.copy()
    rng = proposal_rng('native_model_registration', [source, raster_identity(image), p.tolist()])
    # A configured image always supplies a full unsigned seed. Explicitly
    # seeded ImageSearch callers use the same stream without global RNG state.
    if rng is None:
        return p.tolist() if as_list else p, best, report

    def complete(candidate):
        if objective == 'masked_part':
            return bool(satisfactory(candidate))
        quality = pixel_quality(image, candidate[2])
        return bool(quality and quality['passed'] and
                    (satisfactory is None or satisfactory(candidate)))

    if complete(best):
        report['stop_reason'] = 'analytic_satisfactory'
    else:
        seen = {tuple(np.round(p, 10))}
        active = np.flatnonzero(factors > 0).tolist()

        def probe(trial):
            nonlocal p, best
            if session.reason() or report['proposals'] >= proposals:
                return False
            key = tuple(np.round(trial, 10))
            if key in seen or not np.isfinite(trial).all() or (valid is not None and not valid(trial)):
                return True
            seen.add(key)
            report['proposals'] += 1
            measured = measure(trial.copy())
            if measured is not None and math.isfinite(float(measured[0])):
                report['measured'] += 1
                session.record(event='native_model_candidate', model=source,
                    parameter_names=list(names), parameters=trial.tolist(),
                    error=float(measured[0]), validation_scope='intermediate')
                # A lower local loss cannot silently sacrifice a passing fit.
                if measured[0] < best[0]-1e-9 and (not complete(best) or complete(measured)):
                    p, best = trial.copy(), deepcopy(measured)
            return not complete(best)

        # Coupled restarts change actual coordinates, not just list order.
        for _ in range(4):
            trial = anchor.copy()
            for index in rng.sample(active, min(3, len(active))):
                trial[index] += rng.uniform(-2., 2.)*factors[index]
            report['coupled_starts'] += 1
            if not probe(trial):
                break
        for fraction in (1., .5, .25, .125):
            if complete(best) or session.reason() or report['proposals'] >= proposals:
                break
            order = active.copy()
            rng.shuffle(order)
            for index in order:
                for sign in (-1, 1):
                    trial = p.copy()
                    trial[index] += sign*fraction*factors[index]
                    if not probe(trial):
                        break
                if complete(best) or session.reason() or report['proposals'] >= proposals:
                    break
        report['stop_reason'] = session.reason() or ('pixel_satisfactory_pending_model_checks'
            if complete(best) else 'native_proposals_exhausted')
    session.record(event='native_model_registration', model=source, **report)
    return p.tolist() if as_list else p, best, report
