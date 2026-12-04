"""Reproduce SEARCH-ROUTES-03 bell acceptance without Plan B batteries."""

def main():
    from pathlib import Path
    import hashlib
    import importlib.util
    import json
    import sys
    import time

    import argparse
    parser = argparse.ArgumentParser(description="Fixed ten-case, three-seed acceptance of the bell search adapter.")
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    import numpy as np
    import cv2
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search, tracked_renderer, pixel_quality
    from src.iCCModules.imageCompositeConverterAlarmBell import fit_alarm_bell
    spec = importlib.util.spec_from_file_location('bell_fixture', root / 'tests/test_alarm_bell_runtime.py')
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    renderer = tracked_renderer(fixture.render)

    cases = []
    for row in fixture.MANIFEST['cases']:
        path = root / 'artifacts/images_to_convert' / row['source']
        cases.append((row['source'], cv2.imread(str(path)), row['description'], True))
    for scale, shift, blue in ((1, 0, False), (1, 2, True), (2, 0, True)):
        cases.append((f'independent_{scale}_{shift}_{blue}', fixture.synthetic(scale, shift, blue), fixture.DESCRIPTION, True))
    for omit in ('wave_0', 'clapper'):
        cases.append(('missing_' + omit, fixture.synthetic(omit=omit), fixture.DESCRIPTION, False))
    cases.append(('blank', np.full((40, 42, 3), 255, np.uint8), fixture.DESCRIPTION, False))

    rows = []
    for name, image, description, expected in cases:
        for seed in (17, 18, 2**64-1):
            events = []
            session = ImageSearch(SearchPolicy(seconds=60, max_seconds=60), seed=seed, render_budget=1800,
                                  emit=lambda **values: events.append(values))
            session.bind_reference(image)
            began = time.monotonic()
            with image_search(session):
                h, w = image.shape[:2]
                result = fit_alarm_bell(w, h, description=description, image=image,
                                       render_fn=renderer, error_fn=fixture.error)
            row = dict(case=name, seed=str(seed), expected=expected, candidate=result is not None,
                       source_sha256=hashlib.sha256(image.tobytes()).hexdigest(),
                       description_sha256=hashlib.sha256(description.encode()).hexdigest(),
                       wall_seconds=round(time.monotonic()-began, 4), **session.report())
            if result:
                row.update(error=result['error'], initial_error=result['initial_error'],
                           model_passed=fixture.alarm_bell_semantics(result['svg']) == 1,
                           quality=pixel_quality(image, result['rendered']),
                           svg_sha256=hashlib.sha256(result['svg'].encode()).hexdigest())
            rows.append(row)
            print(name, seed, 'candidate=' + str(row['candidate']), 'renders=' + str(row['renderings']), flush=True)
            args.output.write_text(json.dumps(dict(seconds=60, render_budget=1800, seeds=['17','18',str(2**64-1)], cases=rows), indent=2)+'\n', encoding='utf-8')

    failures = []
    for row in rows:
        if row['candidate'] != row['expected'] or (row['candidate'] and not row['model_passed']):
            failures.append([row['case'], row['seed'], 'model_acceptance'])
        if row['renderings'] > 1746:
            failures.append([row['case'], row['seed'], 'render_budget'])
    if args.baseline:
        baseline = json.loads(args.baseline.read_text(encoding='utf-8'))['cases']
        if len(baseline) != len(rows):
            raise ValueError('Baseline case count changed')
        for before, after in zip(baseline, rows):
            keys = ('case', 'seed', 'source_sha256', 'description_sha256')
            if any(before[key] != after[key] for key in keys):
                raise ValueError('Frozen input or seed changed')
            if before['candidate'] and not after['candidate']:
                failures.append([after['case'], after['seed'], 'lost_model_pass'])
            if before.get('quality', {}).get('passed') and not after.get('quality', {}).get('passed'):
                failures.append([after['case'], after['seed'], 'lost_pixel_pass'])
    report = json.loads(args.output.read_text(encoding='utf-8'))
    report.update(status='failed' if failures else 'passed', failures=failures)
    args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
