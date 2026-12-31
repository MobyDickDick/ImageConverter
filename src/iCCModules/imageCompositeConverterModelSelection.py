"""Compare declared models without losing a valid incumbent to later branches."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import math
from xml.etree import ElementTree as ET

from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    candidate_scope, current_search, pixel_quality, vector_quality_score, vector_candidate_quality,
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


def exhausted_validation_lines(status, params):
    """Keep explicit semantic rejection evidence when no model was selected."""
    lines = ['status='+status]
    report = params.get('model_selection',{})
    if report.get('selected_model') is None:
        reasons = [attempt.get('reason','') for attempt in report.get('attempts',[])]
        rejected = [reason for reason in reasons if reason.startswith((
            'candidate_rejected:object_count:', 'candidate_rejected:logical_object_count:',
            'candidate_rejected:conflicting_', 'candidate_rejected:missing_described_'))]
        if rejected:
            lines += ['status=description_rejected', *['reason='+r for r in rejected]]
    return lines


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
        description_gaps = []
        def validate_supported(content):
            claims = self.assertions
            try:
                validate_svg_assertions(content, claims)
                return
            except DescriptionRejected as exc:
                reason = str(exc)
                prefix = 'primitive_relation:description_scene:'
                if not reason.startswith(prefix):
                    raise
                gap = reason[len(prefix):]
                if not gap.startswith(('uncompiled_relations:', 'unsupported_overlap_')):
                    raise
                partial = deepcopy(claims)
                scene = partial['description_scene']
                scene['uncompiled_relations'] = []
                if gap.startswith('unsupported_overlap_'):
                    # Remove only the unsupported surface condition. All other
                    # object, paint, native-model and relation checks still run.
                    scene['relations'] = [r for r in scene['relations'] if r['kind'] != 'partial_overlap_group']
                validate_svg_assertions(content, partial)
                if reason not in description_gaps:
                    description_gaps.append(reason)
        try:
            svg = candidate['svg']
            root = ET.fromstring(svg)
            if root.tag.rsplit('}', 1)[-1] != 'svg':
                raise ValueError('invalid_svg_root')
            from src.iCCModules.imageCompositeConverterVectorPolicy import pixel_copy_reason
            rejected = pixel_copy_reason(root)
            if rejected:
                raise ValueError(rejected)
            validate_supported(svg)
            from src.iCCModules.imageCompositeConverterCanvas import contain_observed_svg
            h, w = self.image.shape[:2]
            svg = contain_observed_svg(svg, self.image)
            validate_supported(svg)
            # Compare actual saved bytes against the source, never a model's
            # claimed error or its potentially masked/stale returned raster.
            with candidate_scope(self.scope, model):
                raster = self.render_fn(svg, w, h)
            if raster is None:
                return ModelOutcome('exhausted', model, reason='render_unavailable')
            quality = vector_candidate_quality(self.image, raster, svg)
            score = vector_quality_score(quality)
            if not math.isfinite(score):
                raise ValueError('invalid_quality')
        except (ValueError, ET.ParseError, KeyError, TypeError) as exc:
            return ModelOutcome('exhausted', model, reason='candidate_rejected:'+str(exc))
        full = self.scope == 'full_scene' and (
            self.session is None or self.session.is_reference(self.image))
        passed = bool(full and quality['passed'] and not description_gaps)
        # A fitter's explicit failed model gate cannot be promoted by pixels.
        if candidate.get('model_passed') is False:
            return ModelOutcome('exhausted', model, reason='model_rejected')
        result = deepcopy(candidate)
        result.update(svg=svg, rendered=raster.copy(), selection_quality=quality,
                      model_state='passed' if passed else 'draft')
        if description_gaps:
            result['description_gaps'] = description_gaps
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
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import _preserves_supported_lines
        previous=(self.best.candidate or {}).get('selection_quality',{}) if self.best else {}
        if full and (self.rank is None or rank < self.rank) and _preserves_supported_lines(quality,previous):
            self.best, self.rank = outcome, rank
            if self.on_improvement is not None:
                self.on_improvement(deepcopy(result), model)
        return outcome

    def attempt(self, model, fit, *, supported=None):
        if supported is False:
            return self.record(ModelOutcome('unsupported', model, reason='description_not_supported'))
        before = self.session.renderings if self.session is not None else 0
        try:
            from src.iCCModules.imageCompositeConverterNativeRegistration import support_probe
            with support_probe() as contract:
                candidate = fit()
            if supported is None and contract['supported'] is not None:
                supported = contract['supported']
        except DescriptionRejected as exc:
            return self.record(ModelOutcome('exhausted',model,reason='candidate_rejected:'+str(exc)))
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
            return self.record(ModelOutcome(state, model, reason=reason or (
                'description_not_supported' if supported is False else 'no_candidate')))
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
        return dict(description_scene=deepcopy(self.assertions.get('description_scene')),
            state=self.best.state if self.best else (
            'exhausted' if any(a['state'] != 'unsupported' for a in self.attempts)
            or self.stop_reason not in {None, 'models_exhausted'} else 'unsupported'),
            selected_model=self.best.model if self.best else None,
            stop_reason=self.stop_reason, attempts=list(self.attempts))
