"""Policy checks; renderer calls are replaced, no conversions needed."""
import hashlib

import pytest

from src.imageConverterQualityStatus import renderer_status, export_evidence
from tools.run_forty_image_diagnostics import quality_outcome


@pytest.mark.parametrize('second,expected', [(True, 'passed'), (False, 'failed'),
                                           (None, 'unverified')])
def test_renderer_policy_is_shared_with_diagnostics(second, expected):
    renderers = dict(mupdf=dict(satisfactory=True))
    if second is not None:
        renderers['librsvg'] = dict(satisfactory=second)
    assert renderer_status(renderers) == expected
    assert quality_outcome(dict(cases=[{}, dict(renderers=renderers)])) == expected


@pytest.mark.parametrize('case', ['AC0100_L', 'AC0881_M'])
def test_saved_renderer_conflicts_remain_failed(case):
    import json
    from pathlib import Path
    review = json.loads((Path(__file__).resolve().parents[1]/
        'docs/diagnostics_40_run_review_2026-12-13.json').read_text(encoding='utf-8'))
    record = next(r for r in review['records'] if r['filename'] == case+'.jpg')
    renderers = {name: dict(satisfactory=not failures) for name, failures in
                 record['export_failures'][0].items()}
    assert renderer_status(renderers) == 'failed'


def test_evidence_binds_exact_bytes_and_keeps_semantic_acceptance_open(tmp_path, monkeypatch):
    import cv2
    from tools import run_plan_b_variations as gates
    from tools import evaluate_svg_text_baseline as independent
    svg = tmp_path/'result.svg'
    svg.write_bytes(b'<svg width="32" height="32"><circle cx="16" cy="16" r="8"/></svg>')
    monkeypatch.setattr(cv2, 'imread', lambda path: object())
    seen = []

    def measure(image, text, *, render_fn, description):
        seen.append((text, render_fn, description))
        return dict(satisfactory=True)

    monkeypatch.setattr(gates, 'measure_quality', measure)
    result = export_evidence(tmp_path/'source.png', svg, 'Ein Kreis.')
    assert result['svg_sha256'] == hashlib.sha256(svg.read_bytes()).hexdigest()
    assert result['status'] == 'passed'
    assert result['independent_semantic_status'] == 'unverified'
    assert [row[1] for row in seen] == [gates.render, independent.render_librsvg]
    assert all(row[2] == 'Ein Kreis.' for row in seen)


def test_known_failure_is_not_hidden_by_missing_other_renderer():
    assert renderer_status(dict(mupdf=dict(satisfactory=False))) == 'failed'


def test_pixel_pass_cannot_clear_an_unapproved_description_warning(tmp_path, monkeypatch):
    import io
    from PIL import Image
    from src import imageConverterGui as gui
    from src import imageConverterQualityStatus as quality
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    monkeypatch.setattr(quality, 'export_evidence', lambda *a, **k: dict(
        status='draft', pixel_status='passed', description_contract=dict(overall_approval=False),
        renderers=dict(mupdf=dict(satisfactory=True), librsvg=dict(satisfactory=True)),
        independent_semantic_status='unverified'))
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    try:
        source = io.BytesIO()
        Image.new('RGB', (16, 16), 'white').save(source, format='PNG')
        uploaded = jobs.upload('neutral.png', source.getvalue())
        jobs.jobs[uploaded['id']].update(status='done', result=True, quality='passed', description='Ein Kreis.')
        (jobs.folder(uploaded['id'])/'result.svg').write_text(
            '<svg width="16" height="16"><circle cx="8" cy="8" r="5"/></svg>', encoding='utf-8')
        snapshot = jobs.snapshot(uploaded['id'])
        assert snapshot['export_quality']['pixel_status'] == 'passed'
        assert snapshot['description_contract']['overall_approval'] is False
        assert snapshot['quality'] == 'warning' and snapshot['export_draft']
        assert snapshot['export_available']
    finally:
        jobs.close()


@pytest.mark.parametrize('export_status', ['passed','failed','unverified'])
def test_export_snapshot_preserves_the_conversion_failure_message(tmp_path,monkeypatch,export_status):
    import io
    from PIL import Image
    from src import imageConverterGui as gui
    from src import imageConverterQualityStatus as quality
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    monkeypatch.setattr(quality,'export_evidence',lambda *a,**k:
        dict(status=export_status,independent_semantic_status='unverified'))
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    try:
        source = io.BytesIO()
        Image.new('RGB',(16,16),'white').save(source,format='PNG')
        uploaded = jobs.upload('failure.png',source.getvalue())
        job = jobs.jobs[uploaded['id']]
        message = 'Kein geometrisch passender Entwurf gefunden: fehlender Anschluss.'
        job.update(status='error',result=False,quality='warning',message=message,description='Ein Kreis.')
        (jobs.folder(uploaded['id'])/'result.svg').write_text(
            '<svg width="16" height="16"><circle cx="8" cy="8" r="5"/></svg>')
        snapshot = jobs.snapshot(uploaded['id'])
        assert snapshot['export_available']
        assert snapshot['export_quality']['status']==export_status
        assert snapshot['status']=='error' and not snapshot['result']
        assert snapshot['message']==message
    finally:
        jobs.close()
