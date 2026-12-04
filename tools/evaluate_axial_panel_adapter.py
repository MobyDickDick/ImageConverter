"""Fixed-input, three-seed comparison for SEARCH-ROUTES-03 (Actions only)."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import time
from xml.etree import ElementTree as ET

import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, tracked_renderer, pixel_quality
from src.iCCModules.imageCompositeConverterAxialPanel import fit_axial_panel
from tools.evaluate_axial_panel import independent_cases
from tools.run_plan_b_variations import render


def specimens():
    for case in independent_cases():
        yield case['case_id'], case['description'], render(case['svg'], case['width'], case['height']), True
    root = Path(__file__).resolve().parents[1]
    svg = (root/'artifacts/samples/z_201.svg').read_text(encoding='utf-8')
    desc = (root/'artifacts/samples/z_201.txt').read_text(encoding='utf-8').strip()
    yield 'frozen_pink_zones', desc, render(svg, 510, 50), True
    case = list(independent_cases())[2]
    original = render(case['svg'], case['width'], case['height'])
    for damage in ('blank', 'solid', 'mark', 'split', 'wrong_color', 'extra_claim'):
        image, description = original.copy(), case['description']
        if damage == 'blank':
            image[:] = 255
        elif damage == 'solid':
            image[3:-3, 4:-4] = [160, 100, 60]
        elif damage == 'mark':
            image[4:7, 5:15] = 0
        elif damage == 'split':
            image[:, 8:12] = 255
        elif damage == 'wrong_color':
            image = image[:, :, ::-1].copy()
        else:
            description += ' Ein Kreis.'
        yield damage, description, image, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--record-baseline', action='store_true',
                        help='Record exactly the three known mark failures of the pinned historical baseline')
    args = parser.parse_args()
    if args.record_baseline and args.baseline:
        parser.error('--record-baseline cannot compare a current implementation')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    rows, failures = [], []
    renderer = tracked_renderer(render)
    for name, description, image, expected in specimens():
        for seed in (17, 18, 2**64-1):
            session = ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=seed, render_budget=600)
            session.bind_reference(image)
            began = time.monotonic()
            with image_search(session):
                h, w = image.shape[:2]
                result = fit_axial_panel(w, h, description=description, image=image,
                    render_fn=renderer, error_fn=lambda a, b: float(np.mean((a.astype(float)-b)**2)))
            row = dict(case=name, seed=str(seed), expected=expected, candidate=result is not None,
                source_sha256=hashlib.sha256(image.tobytes()).hexdigest(),
                description_sha256=hashlib.sha256(description.encode()).hexdigest(),
                wall_seconds=round(time.monotonic()-began, 4), **session.report())
            if result is not None:
                root = ET.fromstring(result['svg'])
                row.update(quality=pixel_quality(image, result['rendered']), error=result['error'],
                    svg_sha256=hashlib.sha256(result['svg'].encode()).hexdigest(),
                    native_inventory=bool(len(root.findall('{*}rect')) == 1
                        and not root.findall('.//{*}image') and not root.findall('.//{*}path')
                        and len(root.findall('.//{*}stop')) in (2, 4)))
            if (row['candidate'] != expected or
                    (result is not None and (not row['quality']['passed'] or not row['native_inventory']))):
                failures.append([name, str(seed), 'acceptance'])
            if session.renderings > 512:
                failures.append([name, str(seed), 'render_cap'])
            rows.append(row)
            print(name, seed, 'candidate='+str(row['candidate']), 'renders='+str(row['renderings']), flush=True)
    inherited_failures, added_failures = [], failures.copy()
    if args.baseline:
        baseline = json.loads(args.baseline.read_text(encoding='utf-8'))
        if baseline['seconds'] != 60 or baseline['render_budget'] != 600 or len(baseline['cases']) != len(rows):
            raise ValueError('Comparison budget or case count changed')
        for before, after in zip(baseline['cases'], rows):
            if any(before[key] != after[key] for key in ('case', 'seed', 'expected', 'source_sha256', 'description_sha256')):
                raise ValueError('Frozen comparison inputs changed')
            # Preserve successful positive fits. Rejecting a formerly accepted
            # negative control is a correction, not a lost satisfactory model.
            if not after['expected']:
                continue
            if before['candidate'] and not after['candidate']:
                failures.append([after['case'], after['seed'], 'lost_candidate'])
            if before.get('quality', {}).get('passed') and not after.get('quality', {}).get('passed'):
                failures.append([after['case'], after['seed'], 'lost_pixel_pass'])
            if before.get('svg_sha256') != after.get('svg_sha256'):
                failures.append([after['case'], after['seed'], 'changed_satisfactory_analytic_bytes'])
        inherited_failures = [failure for failure in failures if failure in baseline['failures']]
        added_failures = [failure for failure in failures if failure not in baseline['failures']]
    args.output.write_text(json.dumps(dict(seconds=60, render_budget=600,
        status='failed' if failures else 'passed', failures=failures,
        inherited_failures=inherited_failures, added_failures=added_failures,
        cases=rows), indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(failures=failures, inherited_failures=inherited_failures,
                         added_failures=added_failures), indent=2), flush=True)
    if args.record_baseline:
        expected = [['mark', str(seed), 'acceptance'] for seed in (17, 18, 2**64-1)]
        # Historical failures remain visible in baseline.json. Only this exact
        # pinned defect is expected; setup errors or other regressions stay red.
        return int(failures != expected)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
