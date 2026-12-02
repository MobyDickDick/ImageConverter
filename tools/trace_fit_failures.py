"""GitHub-only diagnostic runner for conservative fitter rejection sites."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def main():
    import pytest
    observed = {}
    modules = {'imageCompositeConverterAxialPanel.py', 'imageCompositeConverterHollowCrossPanel.py',
               'imageCompositeConverterLabeledSquare.py', 'imageCompositeConverterSquareStem.py',
               'imageCompositeConverterZigzagPanel.py', 'imageCompositeConverterPairedLinePanel.py', 'imageCompositeConverterNestedPanel.py',
               'imageCompositeConverterCrossedGradientPanel.py', 'imageCompositeConverterInteriorMark.py',
               'imageCompositeConverterThreeWayValve.py', 'imageCompositeConverterArrowPair.py',
               'imageCompositeConverterGradientScene.py', 'imageCompositeConverterSceneVisibility.py',
               'imageCompositeConverterLayeredScene.py', 'imageCompositeConverterFramedPanel.py',
               'imageCompositeConverterSprayPanel.py', 'imageCompositeConverterHouseDisk.py',
               'imageCompositeConverterCheckmark.py', 'imageCompositeConverterSineDiagram.py',
               'imageCompositeConverterArcShaft.py', 'imageCompositeConverterMotorValve.py',
               'imageCompositeConverterShortLabelDisk.py', 'imageCompositeConverterLabeledDisk.py',
               'imageCompositeConverterFlameDisk.py'}

    def describe(value):
        if value is None or isinstance(value, (str, bool, int, float)):
            return value if not isinstance(value, str) else value[:300]
        if hasattr(value, 'shape'):
            if value.size <= 32:
                return value.tolist()
            return dict(shape=list(value.shape), dtype=str(value.dtype))
        if isinstance(value, dict):
            return {str(k): describe(v) for k, v in value.items() if k not in {'svg', 'rendered', 'render_cache'}}
        if isinstance(value, (list, tuple)) and len(value) < 65:
            return [describe(v) for v in value]
        return type(value).__name__

    def trace(frame, event, value):
        nonlocal observed
        if event == 'call':
            # Diagnostics consume call/return state only. Line tracing inside
            # thousands of render probes can itself exhaust an image deadline.
            frame.f_trace_lines = False
        filename = Path(frame.f_code.co_filename).name
        if filename == 'imageCompositeConverterModelSelection.py' and event == 'call' and frame.f_code.co_name == 'record':
            outcome = frame.f_locals.get('outcome')
            if outcome is not None and outcome.state in {'exhausted', 'draft'}:
                print('[model-diagnostic] '+str(outcome.model)+' '+str(outcome.state)+' '+str(outcome.reason)+' '+str((outcome.candidate or {}).get('selection_quality')), flush=True)
        if filename not in modules:
            return None
        if event == 'return' and frame.f_code.co_name in {'fit_zigzag_panel', 'fit_crossed_gradient_panel',
                                                        'fit_square_stem', 'fit_visibility_scene', 'fit_spray_panel'}:
            candidate = value if isinstance(value, dict) else frame.f_locals.get('result')
            image = frame.f_locals.get('image')
            if isinstance(candidate, dict) and candidate.get('geometry_ir') and image is not None:
                from src.iCCModules.imageCompositeConverterGeometryIr import renderGeometryIrToSvgImpl
                candidate = dict(candidate, svg=renderGeometryIrToSvgImpl(image.shape[1], image.shape[0], candidate['geometry_ir']))
            best = frame.f_locals.get('best')
            if not isinstance(candidate, dict) and isinstance(best, tuple) and len(best) == 4:
                if isinstance(best[2],str):  # Local spray objective, error, SVG, raster.
                    candidate = dict(svg=best[2], rendered=best[3], error=best[1])
                else:
                    candidate = dict(svg=best[1], rendered=best[2], error=best[3],
                                     parameters=frame.f_locals.get('p'))
            if isinstance(candidate, dict) and isinstance(candidate.get('svg'),str) and image is not None:
                import cv2
                folder = Path('ci-suite/geometry-diagnostics')
                folder.mkdir(parents=True, exist_ok=True)
                stem = filename.removesuffix('.py')+'-'+str(observed.get(filename, 0))
                (folder/(stem+'.svg')).write_text(candidate['svg'], encoding='utf-8')
                cv2.imwrite(str(folder/(stem+'-source.png')), image)
                cv2.imwrite(str(folder/(stem+'-output.png')), candidate['rendered'])
                (folder/(stem+'.json')).write_text(json.dumps({
                    'parameters': describe(candidate.get('parameters')), 'error': candidate.get('error'),
                    'quality': candidate.get('quality'), 'search_control': candidate.get('search_control')},
                    default=str, indent=2), encoding='utf-8')
        if event == 'return' and frame.f_code.co_name.startswith(('fit_', '_fit_', '_observe_')) and observed.get(filename, 0) < 100:
            observed[filename] = observed.get(filename, 0)+1
            record = dict(file=filename, function=frame.f_code.co_name, line=frame.f_lineno,
                          returned=describe(value), locals={k: describe(v) for k, v in frame.f_locals.items()
                          if not callable(v) and not k.startswith('__') and k != 'render_cache'})
            encoded = json.dumps(record,default=str)
            folder = Path('ci-suite')
            folder.mkdir(parents=True,exist_ok=True)
            with (folder/'fit-diagnostics.jsonl').open('a',encoding='utf-8') as output:
                output.write(encoded+'\n')
            print('[fit-diagnostic] '+encoded, flush=True)
        return trace

    arguments = list(sys.argv[1:])
    runtime_only = '--runtime-only' in arguments
    if runtime_only:
        arguments.remove('--runtime-only')

    class RuntimeDiagnostics:
        def pytest_collection_modifyitems(self, config, items):
            if not runtime_only:
                return
            selected, remaining = [], []
            for item in items:
                target = selected if any(word in item.name for word in (
                    'runtime', 'dispatch', 'insufficient', 'small_pale', 'small_gray',
                    '22x44-probe_07', '22x40-probe_09', 'exact_ci_crop', 'real_variants_retain_marks',
                    'frozen_ci_seed', 'fresh_registered_t', 'independent_native_paths_and_different_sizes',
                    'outlined_rectangle_can_touch', 'all_real_variants_have_both_marks',
                    'outlined_mixed_topology', 'named_scene_is_grounded', 'source_visible_crop',
                    'other_topologies_are_rejected', 'clipped_frame_is_not',
                    'shifted_workbench_variant_passes', 'repeated_native_inventory')) else remaining
                target.append(item)
            items[:] = selected
            config.hook.pytest_deselected(items=remaining)

    sys.settrace(trace)
    try:
        return pytest.main(['-q', '-s', *arguments], plugins=[RuntimeDiagnostics()])
    finally:
        sys.settrace(None)


if __name__ == '__main__':
    raise SystemExit(main())
