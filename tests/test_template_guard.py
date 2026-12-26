"""Prepare source-bound delivery checks without real converter/search workers."""
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import imageConverterTemplateGuard as guard


BASE = '<svg xmlns="http://www.w3.org/2000/svg" width="20" height="40"><!--baseline--><circle cx="10" cy="20" r="5"/></svg>'
WORSE = BASE.replace('baseline', 'worse').replace('r="5"', 'r="2"')


@pytest.fixture
def evidence(tmp_path, monkeypatch):
    monkeypatch.delenv('ICC_TEMPLATE_GUARD_MANIFEST', raising=False)
    monkeypatch.delenv('IMAGE_CONVERTER_SAMPLE_SVG_DIRS', raising=False)
    source = tmp_path/'original.png'
    source.write_bytes(b'source-bound fixture; rendering is injected')
    sample = tmp_path/'sample.svg'
    sample.write_text(BASE, encoding='utf-8')
    monkeypatch.setattr(guard, '_measure', lambda data, svg:
                        (.04, .04) if 'r="2"' in svg else (.01, .01))
    manifest = guard.capture_guard(source, [sample], tmp_path/'guard')
    return source, sample, manifest


def test_snapshot_survives_source_template_removal_and_input_renaming(evidence, tmp_path):
    source, sample, manifest = evidence
    alias = tmp_path/'UPLOAD.png'
    alias.write_bytes(source.read_bytes())
    sample.unlink()
    copied = guard.capture_guard(alias, [], tmp_path/'worker/guard', inherited=[manifest])
    _, references = guard.load_guard(alias, copied)
    assert len(references) == 1 and references[0][1] == BASE
    text, selected = guard.select_svg(alias, WORSE, copied)
    assert text == BASE and selected.is_file()


@pytest.mark.parametrize('broken', ['manifest', 'template', 'source_snapshot', 'original'])
def test_missing_or_changed_comparison_evidence_blocks_delivery(evidence, broken):
    source, sample, manifest = evidence
    payload, references = guard.load_guard(source, manifest)
    if broken == 'manifest':
        manifest.unlink()
    elif broken == 'template':
        references[0][0].write_text(WORSE, encoding='utf-8')
    elif broken == 'source_snapshot':
        (manifest.parent/payload['source_snapshot']).unlink()
    else:
        source.write_bytes(b'changed original')
    with pytest.raises(guard.TemplateGuardError):
        guard.select_svg(source, WORSE, manifest)


@pytest.mark.parametrize('metrics,allowed', [
    ((.005, .005), True), ((.01, .01), True),
    ((.04, .005), False), ((.005, .04), False),
    ((float('nan'), .005), False), ((.01000000001, .005), False),
])
def test_hard_mean_boundary_cannot_be_traded_for_other_metrics(evidence, monkeypatch, metrics, allowed):
    source, sample, manifest = evidence
    monkeypatch.setattr(guard, '_measure', lambda data, svg: metrics if 'r="2"' in svg else (.01, .01))
    text, selected = guard.select_svg(source, WORSE, manifest)
    assert text == (WORSE if allowed else BASE)
    assert (selected is None) == allowed


def test_failed_baseline_measurement_quarantines_unverified_output(evidence, tmp_path, monkeypatch):
    source, sample, manifest = evidence
    output = tmp_path/'result.svg'
    output.write_text(WORSE, encoding='utf-8')
    def unavailable(*args):
        raise ValueError('renderer unavailable')
    monkeypatch.setattr(guard, '_measure', unavailable)
    with pytest.raises(guard.TemplateGuardError):
        guard.enforce_file(source, output, manifest)
    assert not output.exists()
    assert next(tmp_path.glob('result.svg.blocked-*')).read_text(encoding='utf-8') == WORSE
    assert sample.read_text(encoding='utf-8') == BASE


def test_inherited_guard_is_mandatory_for_atomic_publication(evidence, tmp_path, monkeypatch):
    from src.imageConverterRecovery import atomic_svg
    source, sample, manifest = evidence
    monkeypatch.setenv('ICC_TEMPLATE_GUARD_MANIFEST', str(manifest))
    output = tmp_path/'worker/result.svg'
    output.parent.mkdir()
    with guard.template_guard(source, output.parent):
        atomic_svg(output, WORSE)
        report = guard.guarded_report(dict(passed=True, improved=True, final_quality={}), output)
    assert output.read_text(encoding='utf-8') == BASE
    assert not report['passed'] and not report['improved']
    assert 'final_quality' not in report
    manifest.unlink()
    with pytest.raises(guard.TemplateGuardError):
        with guard.template_guard(source, output.parent):
            pytest.fail('missing mandatory manifest must not start work')


@pytest.mark.parametrize('route', ['sample', 'components', 'draft'])
def test_direct_worker_entrypoints_establish_the_guard(evidence, tmp_path, monkeypatch, route):
    from src import imageConverterSample, imageConverterComponents, imageConverterDraft
    from src.imageConverterRecovery import atomic_svg
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    source, sample, manifest = evidence
    monkeypatch.setenv('ICC_TEMPLATE_GUARD_MANIFEST', str(manifest))
    output = tmp_path/route/'result.svg'
    output.parent.mkdir()
    @contextmanager
    def search(*args, **kwargs):
        yield SimpleNamespace(renderings=0, report=lambda:{}, reason=lambda:None)
    monkeypatch.setattr(portfolio, 'standalone_image_search', search)
    def worker(*args, **kwargs):
        atomic_svg(output, WORSE)
        return dict(result=True, passed=True, improved=True)
    if route == 'sample':
        monkeypatch.setattr(imageConverterSample, '_refine', worker)
        monkeypatch.setattr(imageConverterSample, 'preserve_sample_error_floor', lambda *args:args[-1])
        report = imageConverterSample.refine(source, sample, output, 'Ein Kreis.', 1., seed=1)
    elif route == 'components':
        monkeypatch.setattr(imageConverterComponents, '_convert', worker)
        report = imageConverterComponents.convert(source, output, 'Ein Kreis.', 1., seed=1)
    else:
        monkeypatch.setattr(imageConverterDraft, '_draft', worker)
        report = imageConverterDraft.draft(source, output, deadline=0., description='Ein Kreis.')
    assert output.read_text(encoding='utf-8') == BASE
    assert not report['passed']


def test_gui_delivery_keeps_guard_when_seed_reuse_is_disabled(evidence, tmp_path):
    from src.imageConverterGui import Jobs
    source, sample, manifest = evidence
    (tmp_path/'source.png').write_bytes(source.read_bytes())
    output = tmp_path/'result.svg'
    output.write_text(WORSE, encoding='utf-8')
    job = dict(template_guard_manifest=str(manifest), sample_disabled=True, use_current_svg=False)
    manager = SimpleNamespace(jobs={'job':job}, folder=lambda key:tmp_path)
    selected = Jobs.guarded_delivery(manager, 'job', output)
    assert selected.read_text(encoding='utf-8') == BASE
    manifest.unlink()
    assert Jobs.guarded_delivery(manager, 'job', output) is None
    assert job['template_guard_error']


def test_batch_final_guard_repairs_late_harmonization_after_source_archival(evidence, tmp_path):
    source, sample, manifest = evidence
    svg_dir = tmp_path/'converted_svgs'
    svg_dir.mkdir()
    output = svg_dir/'original.svg'
    output.write_text(WORSE, encoding='utf-8')
    row = dict(variant='original', status='validated', search_satisfactory=True,
               template_guard_manifest=str(manifest))
    source.unlink()  # comparison uses the verified original snapshot
    guard.enforce_batch_outputs({'original.png':row}, tmp_path, svg_dir)
    assert output.read_text(encoding='utf-8') == BASE
    assert row['status'] == 'draft' and not row['search_satisfactory']


def test_catalogue_isolation_transports_template_snapshot(evidence, tmp_path, monkeypatch):
    import subprocess
    import sys
    from tools import run_catalog_conversion as runner
    source, sample, manifest = evidence
    samples = source.parent/'samples'
    samples.mkdir()
    (samples/(source.stem+'.svg')).write_text(BASE, encoding='utf-8')
    monkeypatch.setattr(runner, 'selected_images', lambda *args:[source])
    monkeypatch.setattr(sys, 'argv', ['catalogue', '--input-dir', str(source.parent),
                                    '--output-dir', str(tmp_path/'output')])
    calls = []
    def captured(command, **kwargs):
        isolated = Path(command[3])/source.name
        copied_manifest = kwargs['env']['ICC_TEMPLATE_GUARD_MANIFEST']
        _, references = guard.load_guard(isolated, copied_manifest)
        calls.append(references[0][1])
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(runner.subprocess, 'run', captured)
    assert runner.main() == 0 and calls == [BASE]


@pytest.mark.parametrize('semantic', ['semantic_ok', 'validated'])
def test_bestlist_status_cannot_bypass_the_mean_floor(semantic):
    from src.iCCModules import imageCompositeConverterBestlist as bestlist
    previous = dict(status='draft', mean_delta2=1.)
    candidate = dict(status=semantic, mean_delta2=4., spatial_quality_score=0.,
                     params=dict(head_style='ac0223_triple_valve'))
    assert not bestlist.isConversionBestlistCandidateBetterImpl(previous, candidate, lambda *args:(True,))
    assert not bestlist.isConversionBestlistCandidateAtLeastAsGoodImpl(previous, candidate)


def test_supervisor_checks_the_actual_worker_handoff(evidence, tmp_path, monkeypatch):
    from contextlib import nullcontext
    from src.iCCModules import imageCompositeConverterDeadline as deadline_module
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import SearchPolicy
    source, sample, manifest = evidence
    monkeypatch.setenv('ICC_TEMPLATE_GUARD_MANIFEST', str(manifest))
    monkeypatch.setattr(deadline_module, 'conversion_awake', lambda **kwargs:nullcontext())
    supervisor = deadline_module.ImageDeadline(SearchPolicy(seconds=10., max_seconds=10.))
    output_dir = tmp_path/'worker_output'
    reports = tmp_path/'reports'
    spec = dict(folder_path=str(source.parent), filename=source.name,
                svg_out_dir=str(output_dir), reports_out_dir=str(reports))
    output = output_dir/(source.stem+'.svg')
    def captured_worker(spec, **kwargs):
        _, references = guard.load_guard(source, supervisor.template_guard_manifest)
        assert references[0][1] == BASE
        output.write_text(WORSE, encoding='utf-8')
        return (dict(status='validated', search_satisfactory=True), False), []
    monkeypatch.setattr(supervisor, '_run', captured_worker)
    (row, failed), failures = supervisor.run(spec, config={}, action={})
    assert output.read_text(encoding='utf-8') == BASE
    assert row['status'] == 'draft' and not row['search_satisfactory']
    assert row['template_guard_manifest']


def test_saved_byte_measurement_is_independent_of_search_exhaustion(evidence, monkeypatch):
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    sentinel = object()
    token = adaptive._SESSION.set(sentinel)
    try:
        def measured(data, svg):
            assert adaptive.current_search() is None
            return .01, .01
        monkeypatch.setattr(guard, '_measure', measured)
        assert guard._quality(b'source', BASE) == (.01, .01)
        assert adaptive.current_search() is sentinel
    finally:
        adaptive._SESSION.reset(token)


@pytest.mark.parametrize('previous_mean', [None, float('inf'), float('nan')])
def test_bestlist_requires_measurable_previous_mean(previous_mean):
    from src.iCCModules import imageCompositeConverterBestlist as bestlist
    previous = dict(status='draft', mean_delta2=previous_mean)
    candidate = dict(status='validated', mean_delta2=0.)
    assert not bestlist.isConversionBestlistCandidateBetterImpl(previous, candidate, lambda *args:(True,))
    assert not bestlist.isConversionBestlistCandidateAtLeastAsGoodImpl(previous, candidate)
