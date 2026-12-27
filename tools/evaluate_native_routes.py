"""Actions-only fixed-input comparison of native route migrations."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions, validate_search_inventory

from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    ImageSearch, SearchPolicy, image_search, pixel_quality, tracked_renderer,
)


def analytic_bytes_changed(before, after):
    """Freeze historical bytes only after pixel AND description acceptance."""
    if 'description_valid' not in before:
        raise ValueError('Historical semantic validation is missing')
    return bool((before.get('quality') or {}).get('passed')
                and before['description_valid']
                and before.get('svg_sha256') != after.get('svg_sha256'))


def description_outcome(svg, description, expected_inventory_rejection=None):
    """Check positive semantics or an explicitly declared inventory negative.

    A general semantic failure cannot stand in for the required negative proof.
    """
    assertions = description_assertions(description)
    valid, error, inventory_error = True, None, None
    try:
        validate_svg_assertions(svg, assertions)
    except ValueError as exc:
        valid, error = False, str(exc)
    if expected_inventory_rejection:
        try:
            validate_search_inventory(svg, assertions)
        except ValueError as exc:
            inventory_error = str(exc)
    return dict(description_valid=valid, description_error=error,
        description_expected_valid=not bool(expected_inventory_rejection),
        expected_inventory_rejection=expected_inventory_rejection,
        inventory_rejection=inventory_error,
        description_contract_passed=(not valid and inventory_error == expected_inventory_rejection
                                     if expected_inventory_rejection else valid))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixtures', type=Path, required=True)
    parser.add_argument('--models', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record-baseline', action='store_true')
    args = parser.parse_args()
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    if args.record_baseline and (args.baseline or commit != 'b943fac955d9b2d24b960ff2110bc5aa81100d17'):
        parser.error('Historical observations require the pinned pre-task main commit')
    fixtures = runpy.run_path(str(args.fixtures.resolve()))
    scenario = fixtures['scenario']
    scenario.__globals__['render'] = tracked_renderer(fixtures['render'])
    rows, failures = [], []
    for model in args.models.replace(' or ', ' ').split():
        if model not in fixtures['MODELS']:
            parser.error('Unknown fixed-input native model: '+model)
        _, image, fit = scenario(model)
        description = fit.__defaults__[0]
        for seed in (17, 18, 2**64-1):
            session = ImageSearch(SearchPolicy(seconds=180, max_seconds=180), seed=seed, render_budget=16000)
            session.bind_reference(image)
            with image_search(session):
                result = fit(image)
            quality = pixel_quality(image, result['rendered']) if result else None
            row = dict(model=model, seed=str(seed),
                source_sha256=hashlib.sha256(str(image.shape).encode()+image.tobytes()).hexdigest(),
                description_sha256=hashlib.sha256(description.encode()).hexdigest(),
                candidate=result is not None, quality=quality, description=description, description_valid=False,
                description_error=None, **session.report())
            if result:
                if 'svg' in result:
                    content = result['svg']
                else:
                    content = fixtures['geometry'].renderGeometryIrToSvgImpl(
                        image.shape[1], image.shape[0], result['geometry_ir'])
                expected_rejection = fixtures.get('EXPECTED_INVENTORY_REJECTIONS', {}).get(model)
                row.update(description_outcome(content, description, expected_rejection))
                if expected_rejection and session.validated:
                    failures.append([model, str(seed), 'negative_fixture_model_confirmed'])
                row['svg_sha256'] = hashlib.sha256(content.encode()).hexdigest()
                directory = args.output.parent/(args.output.stem+'-candidates')
                directory.mkdir(parents=True, exist_ok=True)
                candidate_path = directory/(model+'-'+str(seed)+'.svg')
                candidate_path.write_text(content, encoding='utf-8')
                row['svg_path'] = str(candidate_path.relative_to(args.output.parent))
            if not quality or not quality['passed']:
                failures.append([model, str(seed), 'positive_quality'])
            if result and not row['description_contract_passed']:
                failures.append([model, str(seed), 'description_validation'])
            if session.renderings > 16000:
                failures.append([model, str(seed), 'render_budget'])
            rows.append(row)
            print(model, seed, bool(quality and quality['passed']), session.renderings, flush=True)
    if args.baseline:
        baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
        if baseline['seconds'] != 180 or baseline['render_budget'] != 16000 or len(baseline['cases']) != len(rows):
            raise ValueError('The fixed comparison budget or cohort changed')
        for before, after in zip(baseline['cases'], rows):
            for key in ('model', 'seed', 'source_sha256', 'description_sha256'):
                if before[key] != after[key]:
                    raise ValueError('The fixed native comparison input changed: '+key)
            # Historical libraries may predate a corrected description gate.
            # Recheck the immutable original SVG with today's same semantics;
            # do not trust an older validator or overwrite its candidate file.
            historical_svg = (args.baseline.parent/before['svg_path']).read_text(encoding='utf-8') if before.get('svg_path') else None
            if historical_svg is not None:
                if hashlib.sha256(historical_svg.encode()).hexdigest() != before['svg_sha256']:
                    raise ValueError('Historical candidate hash mismatch')
                before = dict(before)
                try:
                    validate_svg_assertions(historical_svg, description_assertions(after['description']))
                    before['description_valid'] = True
                except ValueError as exc:
                    before['description_valid'] = False
                    before['description_error'] = str(exc)
                after['historical_description_valid'] = before['description_valid']
                after['historical_description_error'] = before.get('description_error')
            if analytic_bytes_changed(before, after):
                failures.append([after['model'], after['seed'], 'changed_satisfactory_analytic_bytes'])
    report = dict(schema_version='native_search_routes_comparison_v1', commit=commit,
        seconds=180, render_budget=16000, historical_observation=args.record_baseline,
        fixture_sha256=hashlib.sha256(args.fixtures.read_bytes()).hexdigest(),
        status='failed' if failures else 'passed', cases=rows, failures=failures)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    # This step observes historical behavior, including any original quality
    # failures. The current comparison step must pass every unchanged gate.
    return 0 if args.record_baseline else int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
