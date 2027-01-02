"""Conflicting side colors must be explained without destroying a better SVG."""
from pathlib import Path
import shutil
import time

import pytest
from PIL import Image, ImageDraw

from src.imageConverterDescriptionCheck import check_description

FIXTURE = Path(__file__).parent/'fixtures/template_color_conflict'
DESCRIPTION = (FIXTURE/'description.txt').read_text(encoding='utf-8')
DIRECT = DESCRIPTION.split(':', 1)[1].strip()


@pytest.mark.parametrize('scale,reverse', [(1, False), (2, False), (1, True)])
def test_side_color_feedback_uses_pixels_without_catalog_or_template(scale, reverse):
    image = Image.new('RGB', (40*scale, 100*scale), 'white')
    draw = ImageDraw.Draw(image)
    for x, color in [(8, 'blue' if reverse else 'red'), (30, 'red' if reverse else 'blue')]:
        draw.rectangle((x*scale, 0, (x+2)*scale, 90*scale), fill=color)
    report = check_description(image, DIRECT)
    assert report['status'] == ('partial' if reverse else 'mismatch')
    assert report['description'] == DIRECT
    assert len(report['checks']) == 2
    if not reverse:
        assert 'Links: Beschreibung verlangt Blau, das Bild zeigt Rot.' in report['message']
        assert 'Rechts: Beschreibung verlangt Rot, das Bild zeigt Blau.' in report['message']


@pytest.mark.parametrize('fault', ['blank', 'missing_color', 'wide', 'short'])
def test_side_color_feedback_abstains_on_insufficient_evidence(fault):
    image = Image.new('RGB', (40, 100), 'white')
    draw = ImageDraw.Draw(image)
    if fault != 'blank':
        draw.rectangle((3, 5, 7 if fault != 'wide' else 24, 90 if fault != 'short' else 20), fill='red')
    if fault not in {'blank', 'missing_color'}:
        draw.rectangle((30, 5, 33, 90), fill='blue')
    report = check_description(image, DIRECT)
    assert not any(c['field'].startswith('Farbe ') for c in report['checks'])


def setup_job(tmp_path, monkeypatch, *, explicit=False):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    manager = gui.Jobs(tmp_path/'jobs')
    manager.project_directory = tmp_path/'project'
    job = dict(id='case', name='neutral.png', width=30, height=80, status='done', result=True,
               quality='warning', description=DIRECT, profile='normal', sample=True,
               sample_explicit=explicit, use_current_svg=True, conversion_policy='description_guided_v1',
               started=time.time(), search_seed=0)
    manager.jobs['case'] = job
    folder = manager.folder('case'); folder.mkdir()
    for name in ['source.png', 'sample.svg', 'result.svg']:
        shutil.copy2(FIXTURE/name, folder/name)
    shutil.copy2(FIXTURE/'result.svg', folder/'live-preview.svg')
    return gui, manager, job, folder


@pytest.mark.parametrize('explicit', [False, True])
@pytest.mark.parametrize('action', ['preview', 'export', 'retain'])
def test_conflicting_template_remains_the_visual_floor(tmp_path, monkeypatch, explicit, action):
    gui, manager, job, folder = setup_job(tmp_path, monkeypatch, explicit=explicit)
    try:
        if action == 'retain':
            gui.retain_best_preview(folder, job)
            assert (folder/'result.svg').read_bytes() == (folder/'sample.svg').read_bytes()
            assert job['retained_start'] and job['quality'] == 'warning'
            assert job['description_error']
        else:
            selected = manager.preview_file('case') if action == 'preview' else manager.export_file('case')
            assert selected == folder/'sample.svg'
    finally:
        manager.close()


@pytest.mark.parametrize('with_template', [False, True])
def test_color_conflict_stops_before_any_converter_is_started(tmp_path, monkeypatch, with_template):
    gui, manager, job, folder = setup_job(tmp_path, monkeypatch)
    job.update(status='running', sample=with_template)
    try:
        with monkeypatch.context() as scope:
            scope.setattr(gui.subprocess, 'Popen', lambda *a, **k: pytest.fail('No worker may start for a known conflict'))
            manager.run('case')
        assert job['description_conflict'] and job['quality'] == 'warning'
        assert 'Beschreibung verlangt Blau, das Bild zeigt Rot' in job['message']
        assert job['result'] == with_template
        assert not (folder/'input').exists()
        if with_template:
            assert (folder/'result.svg').read_bytes() == (folder/'sample.svg').read_bytes()
            snapshot = manager.snapshot('case')
            assert snapshot['export_draft'] and snapshot['quality'] == 'warning'
            assert 'Bitte die Beschreibung korrigieren' in snapshot['message']
    finally:
        manager.close()


def test_reported_template_review_explains_the_color_conflict(tmp_path):
    from src.imageConverterTemplateReview import review_template
    report = review_template(FIXTURE/'source.png', FIXTURE/'sample.svg', tmp_path/'review', DESCRIPTION)
    assert report['primary']['foreground_iou'] > .88
    assert report['independent']['foreground_iou'] > .88
    assert not report['passed'] and report['description_check']['status'] == 'mismatch'
    assert 'Links: Beschreibung verlangt Blau, das Bild zeigt Rot.' in report['message']
    assert 'Bitte die Beschreibung prüfen und korrigieren' in report['message']
