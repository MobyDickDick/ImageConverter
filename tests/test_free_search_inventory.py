"""The user's inventory also bounds failed attempts, recovery and export."""
import json
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from src import imageConverterGui as gui
from src.imageConverterPreview import PreviewPublisher, AttemptJournal
from src.imageConverterSample import render_svg
from src.imageConverterDraftSearch import search, hypotheses
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, validate_search_inventory, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterPrimitiveEvolution import evolve_primitives
from src.iCCModules.imageCompositeConverterRepresentation import logical_inventory

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION = 'Ein Kreis und ein Dreieck.'
BODY = '<circle cx="16" cy="16" r="12" fill="#e51b47"/><polygon points="16,4 6,25 26,25" fill="none" stroke="white"/>'
SVG = f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32">{BODY}</svg>'
EXTRA = SVG.replace('</svg>', '<rect x="2" y="2" width="5" height="7" fill="blue"/></svg>')


@pytest.mark.parametrize('description', [DESCRIPTION, 'ein Kreis und ein Dreieck', 'Ein Kreis und ein Dreieck. '])
def test_two_declared_objects_remain_two_for_every_start(description):
    assertions = description_assertions(description)
    assert assertions['objects'] == dict(circle=1, triangle=1)
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert/AC0301_1L_sia.jpg'))
    starts = hypotheses(image, description, np.random.default_rng(17))
    assert starts
    assert all(sorted(obj['kind'] for obj in program['objects']) == ['circle', 'triangle']
               for program, _ in starts)


@pytest.mark.parametrize('candidate', [EXTRA, SVG.replace(BODY, '<ellipse cx="16" cy="16" rx="9" ry="12"/>'),
                                      SVG.replace('</svg>', BODY+'</svg>')])
def test_foreign_or_repeated_objects_cannot_hide_behind_missing_objects(candidate):
    with pytest.raises(ValueError, match='unexpected_described_objects'):
        validate_search_inventory(candidate, description_assertions(DESCRIPTION))


def test_publisher_hides_extra_forms_even_when_they_match_the_pixels(tmp_path):
    source, output = tmp_path/'source.png', tmp_path/'live-preview.svg'
    pixels = render_svg(EXTRA, 32, 32)
    cv2.imwrite(str(source), pixels[:, :, ::-1])
    publisher = PreviewPublisher(source, output, description=DESCRIPTION)
    try:
        publisher.consider(EXTRA, pixels, bgr=False)
        assert publisher.attempts.count == 0
        assert not output.exists() and not publisher.manual_output.exists()
        publisher.consider(SVG, render_svg(SVG, 32, 32), bgr=False)
        assert publisher.attempts.count == 1
        assert output.is_file() and publisher.manual_output.is_file()
        accepted = output.read_text()
        validate_svg_assertions(accepted, description_assertions(DESCRIPTION))
        publisher.consider(EXTRA, pixels, bgr=False)
        assert publisher.attempts.count == 1
        assert output.read_text() == accepted
    finally:
        publisher.close()


@pytest.mark.parametrize('collector', ['normal', 'sample', 'preview', 'geometric'])
def test_collectors_reject_foreign_forms_even_for_relaxed_drafts(tmp_path, monkeypatch, collector):
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    cv2.imwrite(str(tmp_path/'source.png'), render_svg(EXTRA,32,32)[:, :, ::-1])
    job = dict(description=DESCRIPTION, width=32, height=32, result=False,
               conversion_policy='description_guided_v1', profile='explore5')
    relative = dict(normal='output/converted_svgs/UPLOAD.svg', sample='output/refined.svg',
                    preview='live-preview.svg', geometric='geometric-draft.svg')[collector]
    path = tmp_path/relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(EXTRA)
    if collector == 'normal':
        gui.collect_result(tmp_path, job, 0)
    elif collector == 'sample':
        path.with_suffix('.json').write_text(json.dumps(dict(passed=True, result=True)))
        gui.collect_sample_result(tmp_path, job, 0)
    elif collector == 'preview':
        AttemptJournal(tmp_path).append(EXTRA, 0)
        gui.retain_best_preview(tmp_path, job)
    else:
        gui.collect_geometric_draft(tmp_path, job)
    assert not job['result']
    assert not (tmp_path/'result.svg').exists()


def test_legacy_extra_forms_are_neither_previewed_nor_exported(tmp_path, monkeypatch):
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    jobs = gui.Jobs(tmp_path/'jobs')
    try:
        uploaded = jobs.upload('anonymous.png', cv2.imencode('.png', render_svg(EXTRA,32,32))[1].tobytes())
        job = jobs.jobs[uploaded['id']]
        job.update(description=DESCRIPTION, status='error', result=False)
        folder = jobs.folder(job['id'])
        for name in ('live-preview.svg', 'recovery.svg', 'manual-preview.svg', 'result.svg'):
            (folder/name).write_text(EXTRA)
        AttemptJournal(folder).append(EXTRA, 0)
        assert not jobs.preview_file(job['id']).exists()
        assert jobs.export_file(job['id']) is None
        # The honest incomplete draft can still be manually inspected/saved.
        missing = SVG.replace('<polygon points="16,4 6,25 26,25" fill="none" stroke="white"/>', '')
        (folder/'manual-preview.svg').write_text(missing)
        assert jobs.export_file(job['id']).read_text() == missing
    finally:
        jobs.close()


def test_continuation_discards_an_old_foreign_incumbent_before_rendering(tmp_path, monkeypatch):
    import src.imageConverterSample as sample
    seen, improvements = [], []
    real_render = sample.render_svg
    def checked(svg, w, h):
        validate_search_inventory(svg, description_assertions(DESCRIPTION))
        seen.append(svg)
        return real_render(svg,w,h)
    monkeypatch.setattr(sample, 'render_svg', checked)
    report = search(render_svg(SVG,32,32)[:, :, ::-1], DESCRIPTION, deadline=time.time()+2,
                    seed=17, initial_svg=EXTRA, consider=lambda svg,q: improvements.append(svg), progress=lambda _: None)
    assert seen and improvements and report['evaluations'] > 0
    assert EXTRA not in seen
    assert all(logical_inventory(svg, dict(circle=1,triangle=1)) == dict(circle=1,triangle=1) for svg in seen)


@pytest.mark.parametrize('profile', ['explore5', 'explore10'])
@pytest.mark.per_test_timeout(40, fail_on_timeout=True)
def test_reported_original_through_real_gui_worker_keeps_the_inventory(tmp_path, monkeypatch, profile):
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    # Short acceptance budget exercises real subprocesses, not search quality.
    monkeypatch.setitem(gui.PROFILES, profile, (4, 7))
    jobs = gui.Jobs(tmp_path/'jobs'); jobs.project_directory = tmp_path/'project'
    try:
        uploaded = jobs.upload('anonymous.jpg', (ROOT/'artifacts/images_to_convert/AC0301_1L_sia.jpg').read_bytes())
        jobs.start(uploaded['id'], DESCRIPTION, profile, seed=17, use_current_svg=False)
        jobs.threads[-1].join(25)
        result = jobs.snapshot(uploaded['id'])
        (tmp_path/'job.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        assert result['status'] == 'done' and result['result'], result
        journal = AttemptJournal(jobs.folder(uploaded['id']))
        assert journal.count > 1
        assertions = description_assertions(DESCRIPTION)
        for index in range(1, journal.count+1):
            validate_svg_assertions(journal.read(index)['svg'], assertions)
        svg = jobs.export_file(uploaded['id']).read_text(encoding='utf-8')
        validate_svg_assertions(svg, assertions)
        assert '1 Kreis' in result['inventory_feedback'] and '1 Dreieck' in result['inventory_feedback']
    finally:
        jobs.close()


def test_failed_image_comparison_requests_review_without_claiming_missing_forms(monkeypatch):
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    message = gui.search_inventory_feedback(dict(profile='explore5', status='done',
        description=DESCRIPTION, quality='warning', pixel_quality=dict(passed=False)))
    assert '1 Kreis' in message and '1 Dreieck' in message
    assert 'ergänze sie, falls' in message and 'allein beweist nicht' in message
    assert 'Zusätzliche Formen werden nicht ergänzt' in message


def test_population_on_original_only_renders_the_two_declared_objects(tmp_path):
    image = cv2.imread(str(ROOT/'artifacts/images_to_convert/AC0301_1L_sia.jpg'))
    assertions = description_assertions(DESCRIPTION)
    seen = []
    def checked(svg, w, h):
        validate_svg_assertions(svg, assertions)
        seen.append(svg)
        return render_svg(svg,w,h)[:, :, ::-1].copy()
    fitted = evolve_primitives(image, DESCRIPTION, checked, directory=tmp_path/'memory',
                              seconds=10, max_evaluations=48, seed=17)
    assert fitted and len(seen) > 1
    validate_svg_assertions(fitted['svg'], assertions)
    (tmp_path/'result.svg').write_text(fitted['svg'], encoding='utf-8')
