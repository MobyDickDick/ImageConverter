"""Real SVG hypotheses for semantic and composite shared-search contracts."""
from pathlib import Path
import runpy

import numpy as np

from src.iCCModules import imageCompositeConverterOptimizationGlobalSearch as semantic
from src.iCCModules.imageCompositeConverterConversionComposite import runCompositeIterationImpl
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
from tools.run_plan_b_variations import render


def disk(p):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
            f'<circle cx="{p["cx"]}" cy="{p["cy"]}" r="{p["r"]}" fill="#3868a0"/></svg>')


def semantic_attempt(seed, budget=256):
    vector = runpy.run_path(str(Path(__file__).parent/'detailtests/test_global_search_optimization_helpers.py'))['_Vector']
    image = render(disk(dict(cx=15.,cy=18.,r=9.)), 40, 40)
    params = dict(cx=25., cy=18., r=7., enable_global_search_mode=True, draw_text=False)
    session = ImageSearch(SearchPolicy(seconds=30,max_seconds=30), seed=seed, render_budget=budget)
    session.bind_reference(image)
    calls = []
    def renderer(svg,w,h,**kwargs):
        calls.append(svg)
        return render(svg,w,h)
    def error(original, probe):
        return semantic.fullBadgeErrorForParamsImpl(original, probe,
            fit_to_original_size_fn=lambda _,raster:raster, render_svg_to_numpy_fn=renderer,
            generate_badge_svg_fn=lambda w,h,p:disk(p),
            calculate_error_fn=lambda a,b:float(np.square(a.astype(float)-b).mean()))
    with image_search(session):
        semantic.optimizeGlobalParameterVectorSamplingImpl(image, params, [], rounds=2, samples_per_round=8,
            global_parameter_vector_cls=vector,
            global_parameter_vector_bounds_fn=lambda *args:dict(cx=(10.,30.,False,'native'),
                cy=(18.,18.,True,'fixed'), r=(5.,12.,False,'native')),
            clip_scalar_fn=lambda v,low,high:max(low,min(high,v)), snap_half_fn=lambda v:round(v*2)/2,
            make_rng_fn=lambda seed:np.random.default_rng(seed),
            reanchor_arm_to_circle_edge_fn=lambda *args:None, full_badge_error_for_params_fn=error,
            log_global_parameter_vector_fn=lambda *args,**kwargs:None,
            stochastic_run_seed=0, stochastic_seed_offset=0)
    return params, calls, session


def test_semantic_native_geometry_replays_the_full_seed_and_preserves_locked_coordinates():
    first, calls, session = semantic_attempt(2**64-1)
    again, repeated, _ = semantic_attempt(2**64-1)
    different, alternatives, _ = semantic_attempt(17)
    assert repeated == calls and first['cx'] == again['cx']
    assert set(alternatives) != set(calls) and len(set(calls)) > 8
    assert first['cy'] == different['cy'] == 18.
    assert all('cy="18.0"' in content for content in calls)
    assert not session.validated
    _, _, limited = semantic_attempt(18, budget=8)
    assert limited.renderings == 8 and limited.reason() == 'render_limit'


def composite_attempt(seed):
    def shape(epsilon):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="48">'
                f'<path d="M {5+600*epsilon:.6f} 5 L 5 40 L 55 40 Z" fill="#3868a0"/></svg>')
    target = render(shape(.0253),64,48)
    session = ImageSearch(SearchPolicy(seconds=30,max_seconds=30), seed=seed, render_budget=64)
    session.bind_reference(target)
    calls, saved = [], []
    params = dict(effective_description='Ein Dreieck.')
    def generate(w,h,p,folder,epsilon):
        content = shape(epsilon)
        calls.append(content)
        return content
    with image_search(session):
        runCompositeIterationImpl(max_iterations=4,width=64,height=48,params=params,folder_path='',
            target_img=target,np_module=np,generate_composite_svg_fn=generate,render_svg_to_numpy_fn=render,
            calculate_error_fn=lambda a,b:float(np.square(a.astype(float)-b).mean()),
            create_diff_image_fn=lambda a,b:abs(a.astype(float)-b),
            write_attempt_artifacts_fn=lambda svg,**kwargs:saved.append(svg),
            write_validation_log_fn=lambda lines:None,record_render_failure_fn=lambda *args,**kwargs:None,
            print_fn=lambda *args:None)
    return calls, saved, session, params


def test_composite_search_measures_other_contour_geometry_and_replays_it():
    calls, saved, session, params = composite_attempt(2**64-1)
    again, repeated, _, _ = composite_attempt(2**64-1)
    alternatives, _, _, _ = composite_attempt(17)
    assert calls == again and saved == repeated
    assert len(set(calls)) > 4 and set(alternatives) != set(calls)
    assert params['composite_search_adapter']['scope'] == 'intermediate'
    assert session.renderings <= 64


def test_later_composite_render_failure_retains_the_measured_incumbent():
    target = render(disk(dict(cx=15.,cy=18.,r=9.)),40,40)
    source = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><path d="M 5 5 L 5 30 L 30 30 Z"/></svg>'
    session = ImageSearch(SearchPolicy(seconds=30,max_seconds=30), seed=17, render_budget=32)
    session.bind_reference(target)
    calls, saved = [], []
    def renderer(svg,w,h):
        calls.append(svg)
        return render(svg,w,h) if len(calls)==1 else None
    with image_search(session):
        iteration, error = runCompositeIterationImpl(max_iterations=4,width=40,height=40,
            params=dict(effective_description='Ein Dreieck.'),folder_path='',target_img=target,np_module=np,
            generate_composite_svg_fn=lambda w,h,p,folder,eps:source.replace('5 5',f'{5+eps} 5'),
            render_svg_to_numpy_fn=renderer,
            calculate_error_fn=lambda a,b:float(np.square(a.astype(float)-b).mean()),
            create_diff_image_fn=lambda a,b:None,write_attempt_artifacts_fn=lambda svg,**kwargs:saved.append(svg),
            write_validation_log_fn=lambda lines:None,record_render_failure_fn=lambda *args,**kwargs:None,
            print_fn=lambda *args:None)
    assert iteration==1 and np.isfinite(error) and saved==calls[:1]
    assert session.renderings==2 and not session.validated
