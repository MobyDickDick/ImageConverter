"""Compare declared models without losing a valid incumbent to later branches."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import math
from xml.etree import ElementTree as ET

from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    candidate_scope, current_search, pixel_quality, vector_quality_score,
)
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    DescriptionRejected, description_assertions, validate_svg_assertions,
)


@dataclass(frozen=True)
class ModelOutcome:
    state: str
    model: str | None = None
    candidate: dict | None = None
    reason: str | None = None


class ModelSelection:
    """All proposals keep their model checks; only a full image can pass.

    Legacy fitters use None for both an unsupported construction and a failed
    fit. A declared support predicate resolves this ambiguity. Otherwise actual
    render work distinguishes an exhausted attempt from an unsupported route.
    No model receives a fresh image budget here.
    """

    def __init__(self, image, description, render_fn, *, scope='full_scene',
                 on_improvement=None, stop_fn=None, error_fn=None):
        self.image, self.render_fn, self.scope = image, render_fn, scope
        self.error_fn = error_fn
        self.session = current_search()
        self.on_improvement, self.stop_fn = on_improvement, stop_fn
        self.best = None
        self.rank = None
        self.attempts = []
        self.stop_reason = None
        self.assertions = description_assertions(description)

    def stopped(self):
        if self.stop_fn is not None and self.stop_fn():
            return 'cancelled'
        return self.session.reason() if self.session is not None else None

    def record(self, outcome):
        row = dict(model=outcome.model, state=outcome.state, reason=outcome.reason)
        self.attempts.append(row)
        if self.session is not None:
            self.session.record(event='model_outcome', **row)
        return outcome

    def consider(self, model, candidate):
        if candidate.get('valid') is False:
            return ModelOutcome('exhausted', model, reason='model_rejected')
        try:
            svg = candidate['svg']
            root = ET.fromstring(svg)
            if root.tag.rsplit('}', 1)[-1] != 'svg':
                raise ValueError('invalid_svg_root')
            from src.iCCModules.imageCompositeConverterVectorPolicy import pixel_copy_reason
            rejected = pixel_copy_reason(root)
            if rejected:
                raise ValueError(rejected)
            validate_svg_assertions(svg, self.assertions)
            from src.iCCModules.imageCompositeConverterCanvas import contain_svg, within_canvas, observed_viewport_crop
            h, w = self.image.shape[:2]
            import numpy as np
            border = np.concatenate((self.image[0],self.image[-1],self.image[:,0],self.image[:,-1])).astype(float)
            # A thin/light contour can touch the viewport only through its
            # antialias fringe. It still supplies crop evidence; final pixel
            # and complete-object validation remain mandatory after clipping.
            observed_crop = bool(np.any(np.max(abs(border-np.median(border,axis=0)),axis=1) > 5))
            if observed_crop and not within_canvas(svg,w,h):
                # A source-visible crop is part of the observation. Preserve
                # the registered native assembly instead of shrinking it to
                # reveal paint that the input image never contained.
                svg = observed_viewport_crop(svg,w,h)
            svg = contain_svg(svg, w, h)
            validate_svg_assertions(svg, self.assertions)
            # Compare actual saved bytes against the source, never a model's
            # claimed error or its potentially masked/stale returned raster.
            with candidate_scope(self.scope, model):
                raster = self.render_fn(svg, w, h)
            if raster is None:
                return ModelOutcome('exhausted', model, reason='render_unavailable')
            quality = pixel_quality(self.image, raster)
            score = vector_quality_score(quality)
            if not math.isfinite(score):
                raise ValueError('invalid_quality')
        except (ValueError, ET.ParseError, KeyError, TypeError) as exc:
            return ModelOutcome('exhausted', model, reason='candidate_rejected:'+str(exc))
        full = self.scope == 'full_scene' and (
            self.session is None or self.session.is_reference(self.image))
        passed = bool(full and quality['passed'])
        # A fitter's explicit failed model gate cannot be promoted by pixels.
        if candidate.get('model_passed') is False:
            return ModelOutcome('exhausted', model, reason='model_rejected')
        result = deepcopy(candidate)
        result.update(svg=svg, rendered=raster.copy(), selection_quality=quality,
                      model_state='passed' if passed else 'draft')
        result['selection_error'] = float(quality['normalized_mse'])
        result['error'] = (float(self.error_fn(self.image, raster)) if self.error_fn is not None
                           else result['selection_error'])
        if passed and self.session is not None:
            from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
            with candidate_scope('full_scene', model):
                passed = validated_result(result, self.image)
            result['model_state'] = 'passed' if passed else 'draft'
        if self.session is not None:
            self.session.measured(result['svg'], float(quality['normalized_mse']), source=model,
                scope=self.scope, valid=True, passed=passed)
        outcome = ModelOutcome(result['model_state'], model, result)
        rank = (not passed, score)
        # Strict comparison preserves the earlier bytes on equal quality.
        if full and (self.rank is None or rank < self.rank):
            self.best, self.rank = outcome, rank
            if self.on_improvement is not None:
                self.on_improvement(deepcopy(result), model)
        return outcome

    def attempt(self, model, fit, *, supported=None):
        if supported is False:
            return self.record(ModelOutcome('unsupported', model, reason='description_not_supported'))
        before = self.session.renderings if self.session is not None else 0
        try:
            candidate = fit()
        except TimeoutError:
            self.stop_reason = 'time_limit'
            return self.record(ModelOutcome('exhausted', model, reason='time_limit'))
        # Description rejection is a model failure; unrelated programming and
        # I/O errors are deliberately left visible to the conversion caller.
        except (ValueError, ET.ParseError) as exc:
            return self.record(ModelOutcome('exhausted', model, reason='model_rejected:'+str(exc)))
        if candidate is None:
            rendered = self.session is not None and self.session.renderings > before
            reason = self.stopped()
            state = 'exhausted' if supported or rendered or reason else 'unsupported'
            return self.record(ModelOutcome(state, model, reason=reason or 'no_candidate'))
        try:
            return self.record(self.consider(model, candidate))
        except DescriptionRejected as exc:
            return self.record(ModelOutcome('exhausted', model, reason='candidate_rejected:'+str(exc)))
        except TimeoutError:
            self.stop_reason = 'time_limit'
            return self.record(ModelOutcome('exhausted', model, reason='time_limit'))

    def run(self, models):
        """Models are (name, callable, support-or-None), evaluated lazily."""
        for name, fit, supported in models:
            self.stop_reason = self.stop_reason or self.stopped()
            if self.stop_reason:
                break
            outcome = self.attempt(name, fit, supported=supported)
            if outcome.state == 'passed':
                self.stop_reason = 'satisfactory'
                break
        self.stop_reason = self.stop_reason or self.stopped() or 'models_exhausted'
        if self.best is not None:
            return self.best
        state = 'exhausted' if any(a['state'] != 'unsupported' for a in self.attempts) or self.stop_reason != 'models_exhausted' else 'unsupported'
        return ModelOutcome(state, reason=self.stop_reason)

    def report(self):
        return dict(state=self.best.state if self.best else (
            'exhausted' if any(a['state'] != 'unsupported' for a in self.attempts)
            or self.stop_reason not in {None, 'models_exhausted'} else 'unsupported'),
            selected_model=self.best.model if self.best else None,
            stop_reason=self.stop_reason, attempts=list(self.attempts))
