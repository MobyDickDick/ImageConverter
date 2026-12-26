"""Final delivery must never trade a larger mean pixel error for other objectives."""
from types import SimpleNamespace

import pytest
from PIL import Image

from src import imageConverterGui as gui
from src import imageConverterSample as sample_module
from src import imageConverterPreview as preview
from src.iCCModules.imageCompositeConverterConversionExecution import retainLowestMeanErrorImpl


@pytest.mark.parametrize('candidate_mean', [4., float('inf'), float('nan'), 1.000000001])
def test_batch_final_mean_floor_rejects_worse_or_unknown_output(candidate_mean):
    content, pixels, mean, std, retained = retainLowestMeanErrorImpl(
        'new', 'new pixels', candidate_mean, 0., ['template', 'older result'],
        target='source', width=20, height=40,
        render=lambda svg, w, h: svg,
        statistics=lambda target, svg: (1. if svg == 'template' else 2., .5))
    assert retained and content == pixels == 'template'
    assert mean == 1. and std == .5


@pytest.mark.parametrize('candidate_mean', [.5, 1.])
def test_batch_final_mean_floor_allows_equal_or_lower_error(candidate_mean):
    result = retainLowestMeanErrorImpl('new', 'pixels', candidate_mean, 0., ['template'],
        target='source', width=20, height=40, render=lambda svg, w, h: svg,
        statistics=lambda target, svg: (1., .5))
    assert result == ('new', 'pixels', candidate_mean, 0., False)


@pytest.mark.parametrize('route', ['description_restart', 'independent_regression', 'missing_output'])
def test_direct_sample_delivery_checks_untouched_template(tmp_path, monkeypatch, route):
    original = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="40"><circle cx="10" cy="20" r="5"/></svg>'
    candidate = original.replace('r="5"', 'r="2"')
    source, sample, output = tmp_path/'source.png', tmp_path/'sample.svg', tmp_path/'result.svg'
    Image.new('RGB', (20, 40), 'white').save(source)
    sample.write_text(original)
    if route != 'missing_output':
        output.write_text(candidate)
    baseline = dict(passed=False, normalized_mse=.01)
    monkeypatch.setattr(sample_module, 'render_svg', lambda svg, w, h: svg)
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    monkeypatch.setattr(adaptive, 'pixel_quality', lambda target, svg:
        baseline if 'r="5"' in svg else dict(baseline, normalized_mse=.005 if route == 'independent_regression' else .04))
    monkeypatch.setattr(preview, 'standards_quality', lambda target, svg:
        baseline if 'r="5"' in svg else dict(baseline, normalized_mse=.04))
    report = sample_module.preserve_sample_error_floor(source, sample, output, 'Ein Kreis.',
        dict(result=True, passed=True, improved=True, restarted_from_description=True))
    assert output.read_text() == sample_module.prepare_sample(sample.read_bytes(), 20, 40)
    assert sample.read_text() == original
    assert report['result'] and not report['passed'] and not report['improved']
    assert report['final_mse'] == .01
    assert report['stop_reason'] == 'sample_error_floor_retained'


@pytest.mark.parametrize('origin', ['Geladene Vorlage', 'Vorhandenes SVG', 'Bisheriges Ergebnis'])
def test_project_delivery_cannot_override_lower_mean_even_with_better_other_metrics(tmp_path, monkeypatch, origin):
    target = tmp_path/'project.svg'
    result = tmp_path/'result.svg'
    target.write_text('old')
    result.write_text('new')
    baseline = dict(passed=False, normalized_mse=.01, foreground_mse=.1,
                    foreground_iou=.3, edge_alignment=.3,
                    observed_foreground_pixels=10, output_foreground_pixels=10)
    better_edges = dict(baseline, passed=True, normalized_mse=.04,
                        foreground_iou=.99, edge_alignment=.99)
    job = dict(status='done', result=True, sample=True, sample_origin=origin,
               use_current_svg=True, description='Ein Kreis.')
    manager = SimpleNamespace(jobs={'job':job}, folder=lambda key:tmp_path,
                              project_svg=lambda job:target)
    monkeypatch.setattr(gui, 'result_description_error', lambda *args:'')
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda source, path:
                        baseline if path == target else better_edges)
    gui.Jobs.publish_best(manager, 'job')
    assert target.read_text() == 'old'
    assert job['project_save']['status'] == 'unchanged'


def test_shared_quality_gate_rejects_even_tiny_mean_regression():
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_improves
    baseline = dict(passed=False, normalized_mse=.01, foreground_mse=.1,
                    foreground_iou=.5, edge_alignment=.5)
    improved_edges = dict(baseline, normalized_mse=.010000001, foreground_iou=.9, edge_alignment=.9)
    assert not vector_quality_improves(improved_edges, baseline)


def test_seed_retry_cannot_replace_lower_mean_with_newly_passing_result(tmp_path, monkeypatch):
    from src.imageConverterSeedRetry import SeedRetry
    candidate = tmp_path/'result.svg'
    candidate.write_text('candidate')
    frozen = tmp_path/'seed-best.svg'
    frozen.write_text('previous')
    job = dict(description='Ein Kreis.', search_seed=17)
    manager = SimpleNamespace(jobs={'job':job}, folder=lambda key:tmp_path,
                              export_file=lambda *args, **kwargs:candidate)
    retry = SeedRetry.__new__(SeedRetry)
    retry.jobs = manager
    session = dict(root_id='job', best_job_id='previous', best_quality=dict(normalized_mse=.01))
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda *args:dict(
        passed=True, normalized_mse=.04, observed_foreground_pixels=10, output_foreground_pixels=10))
    retry.consider('job', session)
    assert session['best_job_id'] == 'previous'
    assert frozen.read_text() == 'previous'


def test_sample_floor_writes_the_measured_svg_without_second_canvas_fit(tmp_path, monkeypatch):
    from src import imageConverterTemplateGuard as guard
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    from src.imageConverterRecovery import atomic_svg
    source, sample, output = tmp_path/'source.png', tmp_path/'sample.svg', tmp_path/'result.svg'
    original = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="40">'
                '<circle cx="-2" cy="20" r="5"/></svg>')
    Image.new('RGB', (20, 40), 'white').save(source)
    sample.write_text(original, encoding='utf-8')
    prepared = sample_module.prepare_sample(sample.read_bytes(), 20, 40)
    worse = prepared.replace('r="5"', 'r="2"')
    output.write_text(worse, encoding='utf-8')
    baseline = dict(passed=False, normalized_mse=.01)
    measured_svgs = []
    def rendered(svg, width, height):
        measured_svgs.append(svg)
        return svg
    monkeypatch.setattr(sample_module, 'render_svg', rendered)
    monkeypatch.setattr(adaptive, 'pixel_quality', lambda target, svg:
                        dict(baseline, normalized_mse=.01 if 'r="5"' in svg else .04))
    monkeypatch.setattr(preview, 'standards_quality', lambda target, svg:
                        dict(baseline, normalized_mse=.01 if 'r="5"' in svg else .04))
    monkeypatch.setattr(guard, '_measure', lambda data, svg:
                        (.01, .01) if 'r="5"' in svg else (.04, .04))
    monkeypatch.delenv('ICC_TEMPLATE_GUARD_MANIFEST', raising=False)
    monkeypatch.delenv('IMAGE_CONVERTER_SAMPLE_SVG_DIRS', raising=False)
    monkeypatch.setattr(canvas, 'contain_svg', lambda *args, **kwargs:
                        pytest.fail('The measured template must not be fitted again during saving.'))
    with guard.template_guard(source, tmp_path/'worker', templates=[sample]):
        report = sample_module.preserve_sample_error_floor(source, sample, output, 'Ein Kreis.', {})
        assert output.read_text(encoding='utf-8') == prepared == measured_svgs[0]
        assert sample.read_text(encoding='utf-8') == original
        assert report['final_mse'] == .01 and not report['passed']
        # Disabling the second canvas fit does not disable the quality guard.
        atomic_svg(output, worse, normalize=False)
        assert 'r="5"' in output.read_text(encoding='utf-8')
        assert 'r="2"' not in output.read_text(encoding='utf-8')
