"""Try analytic geometric models; never encode raster pixels as SVG shapes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time


def saved_start_paths(folder):
    """Best measured starts first; reject paths escaping the start directory."""
    folder = Path(folder)
    ordered = []
    try:
        manifest = json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        for item in sorted(manifest['candidates'],key=lambda row:tuple(row['rank'])):
            path = folder/item['file']
            if path.resolve().is_relative_to(folder.resolve()) and path.suffix.casefold()=='.svg':
                ordered.append(path)
    except (OSError,ValueError,KeyError,TypeError):
        pass
    return list(dict.fromkeys([*ordered,*sorted(folder.glob('*.svg'))]))


def draft(source: Path, output: Path, *, deadline: float, description='', seed=0):
    from src.imageConverterTemplateGuard import template_guard, guarded_report
    with template_guard(source, output.parent, templates=[output] if output.is_file() else []):
        report = guarded_report(_draft(source, output, deadline=deadline, description=description, seed=seed), output)
        from src.imageConverterCatalog import atomic_json
        atomic_json(output.with_suffix('.json'), report)
        return report


def _draft(source: Path, output: Path, *, deadline: float, description='', seed=0):
    import numpy as np
    from PIL import Image
    from src.imageConverterSample import prepare_sample, render_svg
    from src.imageConverterPreview import atomic_preview, publish_preview
    from src.iCCModules.imageCompositeConverterSearchPortfolio import standalone_image_search
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    from src.iCCModules.imageCompositeConverterNonCompositeRuntime import scene_reconstruction_fitters
    from src.iCCModules.imageCompositeConverterTwoWayValve import fit_two_way_valve

    with Image.open(source) as opened:
        rgb = np.asarray(opened.convert('RGB'))
    image = rgb[:, :, ::-1].copy()
    height, width = image.shape[:2]
    report = dict(passed=False, model_confirmed=False, result=False, evaluations=0,
                  stop_reason='no_geometric_model', source='analytic_geometry')
    best = None
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_search_inventory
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
            validate_search_inventory(svg, assertions)
            from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
            validate_known_geometry(svg,assertions)
        except ValueError:
            return
        pixels = render_svg(svg,width,height)
        if pixels is None:
            return
        quality = vector_candidate_quality(image,pixels[:,:,::-1],svg)
        from src.imageConverterDraftSearch import candidate_rank
        rank = candidate_rank(svg,quality,assertions)
        if best is None or rank < best:
            best = rank
            atomic_preview(output, svg)
            # The publisher owns the cross-process preview incumbent. Writing
            # here bypassed its description check and replaced good geometry
            # with the first candidate of a new search phase.
            if pixels is not None:
                publish_preview(svg, pixels, bgr=False)
            report.update(result=True, model=model, pixel_quality=quality)
            save_progress()

    save_progress()
    def render(svg, w, h):
        try:
            validate_search_inventory(svg, assertions)
        except ValueError:
            return None
        pixels = render_svg(svg, w, h)
        return None if pixels is None else pixels[:, :, ::-1].copy()
    from src.iCCModules.imageCompositeConverterSceneConstraints import continuous_program
    native_scene = continuous_program(description)
    fitters = (() if native_scene is not None else
               ((fit_two_way_valve, 'two_way_valve'), *scene_reconstruction_fitters()))
    with standalone_image_search(str(source.resolve()), seconds=max(.001, deadline-time.time()),
                                 seed=seed,directory=output.parent/'output'/'search',
                                 render_budget=1000000, primitive_exploration=True) as session:
        session.bind_reference(image)
        # Keep a previous phase's vector before exploring poorer branches.
        starts = []
        saved_starts = output.parent/'search-starts'
        reuse = os.environ.get('ICC_GUI_USE_STARTS', '1') != '0'
        # Preserve the displayed incumbent first. Saved alternatives must not
        # all be rendered before independent exploration gets any time.
        saved_paths = saved_start_paths(saved_starts) if reuse else []
        np.random.default_rng(seed).shuffle(saved_paths)
        starts_deadline = min(deadline,time.time()+max(.1,(deadline-time.time())*.15))
        for path in (*((output.with_name('sample.svg'),) if reuse else ()),
                     output, output.with_name('result.svg'), output.with_name('live-preview.svg'),
                     *saved_paths,
                     ):
            if starts and time.time()>=starts_deadline:
                break  # Remaining indexed observations still enter incrementally.
            if path.is_file() and time.time()<deadline:
                try:
                    svg=prepare_sample(path.read_bytes(),width,height)
                    if svg in starts:
                        continue
                    starts.append(svg)
                    if len(starts) == 1:
                        raster=render(svg,width,height)
                        if raster is not None:
                            consider(svg,vector_candidate_quality(image,raster,svg),model='previous_draft')
                except (OSError,ValueError,SyntaxError):
                    pass
        def observations():
            configuration = saved_starts/'history.json'
            if configuration.is_file():
                from src.imageConverterHistoryIndex import HistoryIndex
                settings = json.loads(configuration.read_text(encoding='utf-8'))
                with HistoryIndex(Path(settings['database'])) as history:
                    yield from history.observations(settings['source'])
                return
            journals = [saved_starts/'history.jsonl',output.parent/'attempts.jsonl']
            for journal in journals:
                if not journal.is_file():
                    continue
                with journal.open(encoding='utf-8') as stream:
                    for line in stream:
                        if time.time() >= deadline:
                            return
                        try:
                            record = json.loads(line)
                            yield record
                        except (ValueError, KeyError, TypeError, SyntaxError):
                            continue
        from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
        model_deadline = min(deadline,time.time()+min(20.,max(0.,deadline-time.time())*.15))
        try:
            selection = ModelSelection(image, description, render,
                stop_fn=lambda: time.time() >= model_deadline,
                on_improvement=lambda result, name: consider(result['svg'],
                    vector_candidate_quality(image, result['rendered'], result['svg']), model=name))
        except ValueError as exc:
            report['model_selection'] = dict(state='unsupported', reason=str(exc), attempts=[])
        else:
            selection.run((name, lambda fitter=fitter: fitter(width, height,
                description=description, image=image, render_fn=render,
                error_fn=lambda a, b: float(np.mean((a.astype(float)-b.astype(float))**2)/255**2),
                **({'require_quality': False} if fitter is fit_two_way_valve else {})), None)
                for fitter, name in fitters)
            report['model_selection'] = selection.report()
            if native_scene is not None:
                report['model_selection'].update(state='delegated',reason='continuous_native_scene')
        if time.time() >= deadline or session.time_reason():
            report['stop_reason'] = 'time_limit'
        # A declined model or a mediocre saved SVG is a starting point, never
        # a reason to abandon the user's remaining search time.
        if time.time()<deadline and not session.time_reason():
            from src.imageConverterDraftSearch import search
            def progress(values):
                save_progress(dict(values, stop_reason='searching'))
            report.update(search(image, description, deadline=deadline, seed=seed,
                                 consider=consider, progress=progress,
                                 initial_svg=starts[0] if reuse and starts else
                                     output.read_text(encoding='utf-8') if output.is_file() else None,
                                 initial_svgs=starts, historical_observations=observations()))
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
