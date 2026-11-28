"""Try analytic geometric models; never encode raster pixels as SVG shapes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import time


def draft(source: Path, output: Path, *, deadline: float, description='', seed=0):
    import numpy as np
    from PIL import Image
    from src.imageConverterSample import prepare_sample, render_svg
    from src.imageConverterPreview import atomic_preview, publish_preview
    from src.iCCModules.imageCompositeConverterSearchPortfolio import standalone_image_search
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality, vector_quality_score
    from src.iCCModules.imageCompositeConverterNonCompositeRuntime import scene_reconstruction_fitters
    from src.iCCModules.imageCompositeConverterTwoWayValve import fit_two_way_valve
    from src.iCCModules.imageCompositeConverterPartitionedRhombus import fit_partitioned_rhombus

    with Image.open(source) as opened:
        rgb = np.asarray(opened.convert('RGB'))
    image = rgb[:, :, ::-1].copy()
    height, width = image.shape[:2]
    report = dict(passed=False, model_confirmed=False, result=False, evaluations=0,
                  stop_reason='no_geometric_model', source='analytic_geometry')
    best = None
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    try:
        assertions = description_assertions(description)
    except ValueError:
        assertions = None

    def save_progress(values=None):
        if values:
            report.update(values)
        report['elapsed_seconds'] = round(time.time()-started, 3)
        temporary = output.with_suffix('.json.tmp')
        temporary.write_text(json.dumps(report), encoding='utf-8')
        temporary.replace(output.with_suffix('.json'))
        print('Geometrische Suche: '+json.dumps({key: report[key] for key in
            ('evaluations','distinct_geometries','improvements','elapsed_seconds','stop_reason') if key in report}), flush=True)

    def consider(svg, quality, *, model='free_primitive_search'):
        nonlocal best
        svg = prepare_sample(svg.encode('utf-8'), width, height)
        try:
            if assertions is None:
                raise ValueError('unresolved_description')
            validate_svg_assertions(svg, assertions)
            description_error = False
        except ValueError:
            description_error = True
        rank = (description_error, not quality['passed'], vector_quality_score(quality))
        if best is None or rank < best:
            best = rank
            atomic_preview(output, svg)
            # The publisher owns the cross-process preview incumbent. Writing
            # here bypassed its description check and replaced good geometry
            # with the first candidate of a new search phase.
            pixels = render_svg(svg, width, height)
            if pixels is not None:
                publish_preview(svg, pixels, bgr=False)
            report.update(result=True, model=model, pixel_quality=quality)
            save_progress()

    save_progress()
    def render(svg, w, h):
        pixels = render_svg(svg, w, h)
        return None if pixels is None else pixels[:, :, ::-1].copy()
    fitters = ((fit_partitioned_rhombus, 'partitioned_rhombus'),
               (fit_two_way_valve, 'two_way_valve'), *scene_reconstruction_fitters())
    with standalone_image_search(str(source.resolve()), seconds=max(.001, deadline-time.time()),
                                 seed=seed, render_budget=1000000, primitive_exploration=True) as session:
        session.bind_reference(image)
        # Keep a previous phase's vector before exploring poorer branches.
        for path in (output, output.with_name('result.svg'), output.with_name('live-preview.svg')):
            if path.is_file() and time.time()<deadline:
                try:
                    svg=prepare_sample(path.read_bytes(),width,height)
                    raster=render(svg,width,height)
                    if raster is not None:
                        consider(svg,vector_candidate_quality(image,raster,svg),model='previous_draft')
                except (OSError,ValueError,SyntaxError):
                    pass
        for fitter, name in fitters:
            if time.time() >= deadline or session.time_reason():
                report['stop_reason'] = 'time_limit'
                break
            try:
                result = fitter(width, height, description=description, image=image, render_fn=render,
                    error_fn=lambda a, b: float(np.mean((a.astype(float)-b.astype(float))**2)/255**2),
                    **({'require_quality': False} if fitter is fit_two_way_valve else {}))
                if result is None:
                    continue
                svg = prepare_sample(result['svg'].encode('utf-8'), width, height)
                rendered = render(svg, width, height)
                if rendered is None:
                    break
                quality = vector_candidate_quality(image, rendered, svg)
            except (ValueError, SyntaxError) as exc:
                report.setdefault('model_errors', []).append(f'{name}: {exc}')
                continue
            consider(svg, quality, model=name)
            if quality['passed']:
                break
        # A declined model or a mediocre saved SVG is a starting point, never
        # a reason to abandon the user's remaining search time.
        if time.time()<deadline and not session.time_reason():
            from src.imageConverterDraftSearch import search
            def progress(values):
                save_progress(dict(values, stop_reason='searching'))
            report.update(search(image, description, deadline=deadline, seed=seed,
                                 consider=consider, progress=progress))
        report['evaluations'] = session.renderings
    save_progress()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--deadline', type=float, required=True)
    parser.add_argument('--description', type=Path)
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    description = args.description or args.output.parent/'preview-description.txt'
    text = description.read_text(encoding='utf-8') if description.is_file() else ''
    draft(args.source, args.output, deadline=args.deadline, description=text, seed=args.seed)


if __name__ == '__main__':
    main()
