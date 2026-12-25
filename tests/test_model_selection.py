"""SEARCH-ROUTES-02: real saved SVGs, continuation and incumbent retention."""
import numpy as np
import pytest

from src.imageConverterSample import render_svg
from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    ImageSearch, SearchPolicy, image_search, tracked_renderer,
)
from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection


DESCRIPTION = 'Das Motiv enthält genau einen Kreis.'


def svg(x=24, radius=14):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48">'
            f'<circle cx="{x}" cy="24" r="{radius}" fill="#555555"/></svg>')


@tracked_renderer
def render(text, w, h):
    return render_svg(text, w, h)


def candidate(text):
    # The claimed error and raster are intentionally untrustworthy.
    return dict(svg=text, rendered=np.zeros((48, 48, 3), np.uint8), error=0., source='test')


TARGET = render_svg(svg(), 48, 48)


def selection(session, **kwargs):
    target = TARGET.copy()
    session.bind_reference(target)
    return ModelSelection(target, DESCRIPTION, render, **kwargs)


def test_source_visible_crop_preserves_native_registration_and_passes_pixels():
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterCanvas import within_canvas
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    import cv2
    import fitz
    native = svg(x=3, radius=14)
    # Source observation must retain the declared crop. The GUI renderer
    # deliberately contains an unmarked upload before rendering its preview.
    target = render_svg_to_numpy_inprocess(native,48,48,fitz_module=fitz,np_module=np,cv2_module=cv2)
    assert target is not None
    session = ImageSearch(SearchPolicy(), render_budget=32)
    session.bind_reference(target)
    with image_search(session):
        result = ModelSelection(target,DESCRIPTION,render).run([('cropped',lambda:candidate(native),True)])
    assert result.state == 'passed', (result, session.report())
    saved = result.candidate['svg']
    assert within_canvas(saved,48,48)
    circle = next(e for e in ET.fromstring(saved).iter() if e.tag.endswith('circle'))
    assert float(circle.get('cx')) == 3 and float(circle.get('r')) == 14
    np.testing.assert_array_equal(render_svg(saved,48,48),target)


@pytest.mark.parametrize('seed', [17, 2**64-1])
def test_bad_first_model_cannot_block_a_passing_second_model(seed):
    session = ImageSearch(SearchPolicy(), seed=seed, render_budget=32)
    with image_search(session):
        search = selection(session)
        result = search.run([
            ('first', lambda: candidate(svg(8, 5)), True),
            ('second', lambda: candidate(svg()), True),
            ('unvisited', lambda: pytest.fail('full pass may stop model dispatch'), True),
        ])
    assert result.state == 'passed' and result.model == 'second'
    assert [a['state'] for a in search.attempts] == ['draft', 'passed']
    assert session.validated and session.renderings == 2
    assert result.candidate['selection_error'] == 0.


@pytest.mark.parametrize('stop', ['timeout', 'cancel', 'deadline', 'render_limit'])
def test_best_draft_is_published_before_later_failure_and_survives_stop(stop, tmp_path):
    now = [0.]
    session = ImageSearch(SearchPolicy(seconds=10, max_seconds=10), clock=lambda: now[0],
                          render_budget=1 if stop == 'render_limit' else 32)
    output = tmp_path/'best.svg'
    cancelled = [False]
    with image_search(session):
        search = selection(session, stop_fn=lambda: cancelled[0],
            on_improvement=lambda result, name: output.write_text(result['svg'], encoding='utf-8'))
        def later():
            assert output.is_file()
            if stop == 'timeout':
                raise TimeoutError('worker deadline')
            if stop == 'cancel':
                cancelled[0] = True
            if stop == 'deadline':
                now[0] = 11.
            return candidate(svg(4, 2))
        result = search.run([('best', lambda: candidate(svg(20, 12)), True), ('later', later, True)])
    assert result.state == 'draft' and result.model == 'best'
    assert output.read_text(encoding='utf-8') == result.candidate['svg']
    assert search.stop_reason in {'time_limit', 'cancelled', 'render_limit'}
    assert not session.validated and session.renderings <= session.render_budget


def test_worse_branch_ties_and_mutated_model_buffers_do_not_replace_best():
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        supplied = candidate(svg(20, 12))
        first = search.attempt('first', lambda: supplied)
        assert first.candidate['error'] > 0.  # The model's claimed zero error is ignored.
        supplied['svg'] = svg(4, 2)
        supplied['rendered'][:] = 255
        search.attempt('worse', lambda: supplied)
        search.attempt('tie', lambda: candidate(svg(20, 12)))
    assert search.best is first and search.best.model == 'first'
    assert search.best.candidate['svg'] != supplied['svg']


def test_a_good_full_pass_survives_explicitly_explored_worse_branches():
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        search.attempt('good', lambda: candidate(svg()))
        search.attempt('worse', lambda: candidate(svg(4, 2)))
    assert search.best.state == 'passed' and search.best.model == 'good'


def test_masked_pass_does_not_publish_or_certify_a_full_image():
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session, scope='intermediate',
            on_improvement=lambda *args: pytest.fail('intermediate result published'))
        outcome = search.attempt('masked', lambda: candidate(svg()), supported=True)
    assert outcome.state == 'draft' and outcome.candidate['selection_quality']['passed']
    assert search.best is None and not session.validated


@pytest.mark.parametrize('damage', ['inventory', 'invalid_svg', 'model_gate', 'embedded_image'])
def test_pixels_or_forged_result_flags_cannot_bypass_model_and_description_gates(damage):
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        proposal = candidate(svg())
        if damage == 'inventory':
            proposal['svg'] = svg().replace('<circle', '<ellipse').replace('r="14"', 'rx="14" ry="14"')
        elif damage == 'invalid_svg':
            proposal['svg'] = '<svg><circle'
        elif damage == 'model_gate':
            proposal['valid'] = False
        else:
            proposal['svg'] = svg().replace('</svg>', '<image href="data:image/png;base64,AA=="/></svg>')
        result = search.run([('damaged', lambda: proposal, True)])
    assert result.state == 'exhausted' and result.candidate is None
    assert not session.validated


def test_unsupported_and_exhausted_are_distinct_and_no_replacement_is_invented():
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        unsupported = search.run([('unknown', lambda: None, False)])
        exhausted = selection(session).run([('supported', lambda: None, True)])
    assert unsupported.state == 'unsupported' and unsupported.candidate is None
    assert exhausted.state == 'exhausted' and exhausted.candidate is None
    assert session.renderings == 0


def test_preflight_inventory_rejection_keeps_explicit_evidence_without_rendering():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import DescriptionRejected
    from src.iCCModules.imageCompositeConverterModelSelection import exhausted_validation_lines
    def reject():
        raise DescriptionRejected('object_count:circle:2:1')
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        result = search.run([('fixed_inventory',reject,True)])
    assert result.state=='exhausted' and result.candidate is None
    assert session.renderings==0
    assert 'status=description_rejected' in exhausted_validation_lines('no_result',dict(model_selection=search.report()))


def test_a_stricter_image_contract_rejects_a_model_without_blocking_the_next():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        search = selection(session)
        session.description_assertions = description_assertions('Das Motiv enthält genau zwei Kreise.')
        result = search.run([('incomplete', lambda: candidate(svg()), True),
                             ('next', lambda: None, True)])
    assert result.state == 'exhausted' and result.candidate is None
    assert len(search.attempts) == 2 and not session.validated
    assert not any(row['passed'] for row in session.candidates.values())


@pytest.mark.parametrize('mode,description',[
    ('non_composite',DESCRIPTION),
    ('manual_review','Ein grauer Kreis mit grauem Rand.'),
    ('insufficient_description','Ein grauer Kreis mit grauem Rand.'),
])
def test_non_composite_dispatcher_selects_second_model_and_preserves_evidence(monkeypatch,mode,description):
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    def declared_svg(x=24,radius=14):
        content=svg(x,radius)
        if 'Rand' in description:
            content=content.replace('fill="#555555"','fill="#bbbbbb" stroke="#777777" stroke-width="1.3"')
        return content
    monkeypatch.setattr(runtime, 'scene_reconstruction_fitters', lambda: (
        (lambda *args, **kwargs: candidate(declared_svg(8, 5)), 'first'),
        (lambda *args, **kwargs: candidate(declared_svg()), 'second')))
    target = render_svg(declared_svg(), 48, 48)
    params, outputs = {}, []
    session = ImageSearch(SearchPolicy(), seed=17, render_budget=32)
    with image_search(session):
        result = runtime.runNonCompositeIterationImpl(mode=mode, params=params,
            stripe_strategy=None, semantic_mode_visual_override=False, width=48, height=48,
            base_name='neutral', description=description, perc_img=target, img_path='neutral.png',
            print_fn=lambda *a: None, render_embedded_raster_svg_fn=lambda *a: None,
            build_gradient_stripe_svg_fn=lambda *a: None,
            build_gradient_stripe_validation_log_lines_fn=lambda **kw: [],
            write_validation_log_fn=lambda *a: None, render_svg_to_numpy_fn=render,
            record_render_failure_fn=lambda *a, **kw: None,
            write_attempt_artifacts_fn=lambda text, pixels: outputs.append(text),
            calculate_error_fn=lambda a, b: float(np.square(a.astype(float)-b.astype(float)).mean()/255**2))
    assert result is not None and params['model_selection']['state'] == 'passed'
    assert params['model_selection']['selected_model'] == 'second'
    assert len(outputs) == 2 and outputs[0] != outputs[-1]
    np.testing.assert_array_equal(render(outputs[-1], 48, 48), target)


def test_semantic_dispatcher_does_not_stop_at_a_poor_stem_model(monkeypatch):
    from src.iCCModules import imageCompositeConverterSemanticBadgeRuntime as runtime
    monkeypatch.setattr(runtime, 'fit_primitive_assembly', lambda *a, **kw: None)
    monkeypatch.setattr(runtime, 'fit_stem_disk', lambda *a, **kw: candidate(svg(8, 5)))
    monkeypatch.setattr(runtime, 'fit_motor_valve', lambda *a, **kw: candidate(svg()))
    import inspect
    args = {key: (lambda *a, **kw: pytest.fail('unexpected legacy fallback'))
            for key in inspect.signature(runtime.runSemanticBadgeIterationImpl).parameters}
    args.update(width=48, height=48, perc_img=render_svg(svg(), 48, 48),
                perc_base_name='neutral', filename='neutral.png', base='neutral',
                description=DESCRIPTION, params={}, render_svg_to_numpy_fn=render,
                calculate_error_fn=lambda a, b: 0., write_attempt_artifacts_fn=lambda *a: None,
                write_validation_log_fn=lambda *a: None)
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        session.bind_reference(args['perc_img'])
        result = runtime.runSemanticBadgeIterationImpl(**args)
    assert result[2]['model_selection']['selected_model'] == 'semantic_raster_motor_valve'
    assert result[2]['model_selection']['state'] == 'passed'


def test_coarse_badge_mode_reaches_the_complete_scene_portfolio(monkeypatch):
    import inspect
    from src.iCCModules import imageCompositeConverterSemanticBadgeRuntime as runtime
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as scenes
    for name in ('fit_primitive_assembly', 'fit_plain_disk', 'fit_stem_disk', 'fit_motor_valve', 'fit_labeled_disk', 'fit_short_label_disk'):
        monkeypatch.setattr(runtime, name, lambda *a, **kw: None)
    monkeypatch.setattr(scenes, 'scene_reconstruction_fitters', lambda: (
        (lambda *a, **kw: candidate(svg()), 'complete_native_scene'),))
    args = {key: (lambda *a, **kw: pytest.fail('unexpected legacy fallback'))
            for key in inspect.signature(runtime.runSemanticBadgeIterationImpl).parameters}
    target = render_svg(svg(), 48, 48)
    args.update(width=48, height=48, perc_img=target, perc_base_name='neutral',
                filename='neutral.png', base='neutral', description=DESCRIPTION, params={},
                render_svg_to_numpy_fn=render, calculate_error_fn=lambda a, b: 0.,
                write_attempt_artifacts_fn=lambda *a: None, write_validation_log_fn=lambda *a: None)
    session = ImageSearch(SearchPolicy())
    with image_search(session):
        session.bind_reference(target)
        result = runtime.runSemanticBadgeIterationImpl(**args)
    assert result[2]['model_selection']['selected_model'] == 'complete_native_scene'
    assert result[2]['model_selection']['state'] == 'passed'


def test_exhausted_search_retains_explicit_semantic_rejection_evidence():
    from src.iCCModules.imageCompositeConverterModelSelection import exhausted_validation_lines
    report = dict(selected_model=None,attempts=[dict(reason='candidate_rejected:object_count:circle:3:2')])
    lines = exhausted_validation_lines('description_geometry_ir_no_valid_candidate',dict(model_selection=report))
    assert 'status=description_rejected' in lines
    assert 'reason=candidate_rejected:object_count:circle:3:2' in lines
    report['selected_model'] = 'valid_alternative'
    assert exhausted_validation_lines('unused',dict(model_selection=report)) == ['status=unused']
    assert exhausted_validation_lines('no_result',{}) == ['status=no_result']


@pytest.mark.parametrize('seed', [17, 18446744073709551615])
def test_a_real_analytic_fitter_can_win_after_a_bad_first_model(seed):
    from src.iCCModules.imageCompositeConverterPlainDisk import fit_plain_disk
    original = ('<svg xmlns="http://www.w3.org/2000/svg" width="48" height="48">'
                '<rect width="48" height="48" fill="white"/>'
                '<circle cx="22.5" cy="25.25" r="15" fill="#eeeeee" '
                'stroke="#777777" stroke-width="1.3"/></svg>')
    target = render_svg(original, 48, 48)
    session = ImageSearch(SearchPolicy(seconds=10, max_seconds=10), seed=seed, render_budget=384)
    with image_search(session):
        session.bind_reference(target)
        search = ModelSelection(target, 'Ein grauer Kreis mit grauem Rand.', render)
        result = search.run([
            ('bad', lambda: candidate(svg(8, 5).replace('fill="#555555"',
                'fill="#eeeeee" stroke="#777777" stroke-width="1.3"')), True),
            ('analytic', lambda: fit_plain_disk(48, 48,
                description='Ein grauer Kreis mit grauem Rand.', image=target, render_fn=render,
                error_fn=lambda a, b: float(np.square(a.astype(float)-b.astype(float)).mean()/255**2)), True),
        ])
    assert result.state == 'passed' and result.model == 'analytic'
    assert search.attempts[0]['state'] == 'draft'
    assert session.validated and 2 <= session.renderings <= 384
