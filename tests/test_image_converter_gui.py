"""GUI contracts: validated inputs, honest quality labels and isolated attempts."""
from __future__ import annotations

import io
import json
import subprocess
import sys

from PIL import Image
import pytest

from src import imageConverterGui as gui


@pytest.mark.parametrize('size', ['L', 'M', 'S'])
@pytest.mark.parametrize('wording', ['bottom_user', 'tubes_catalog'])
def test_bottom_arrow_user_description_reaches_real_gui_converter(jobs, size, wording):
    from xml.etree import ElementTree as ET
    description = (gui.ROOT/f'tests/fixtures/descriptions/arrow_pair_{wording}.txt').read_text(encoding='utf-8-sig')
    uploaded = jobs.upload('neutral-bottom-arrows.jpg',
                           (gui.ROOT/f'artifacts/images_to_convert/AC0030_{size}.jpg').read_bytes())
    started = jobs.start(uploaded['id'], description, 'quick')
    jobs.threads[-1].join(timeout=75)
    result = jobs.snapshot(started['id'])
    assert result['status'] == 'done' and result['quality'] == 'passed', result
    assert result['pixel_quality']['foreground_iou'] > .97
    assert result['project_save']['status'] == 'saved'
    root = ET.parse(jobs.folder(result['id'])/'result.svg').getroot()
    assert [e.tag.rsplit('}', 1)[-1] for e in root
            if e.tag.rsplit('}', 1)[-1] != 'defs'] == ['rect', 'polygon', 'rect', 'polygon']


@pytest.mark.parametrize('size,wording,fixture', [
    ('L', 'bottom_user', 'arrow_pair_deformed_sample.svg'),
    ('M', 'tubes_catalog', 'arrow_pair_deformed_tubes_sample.svg'),
])
def test_gui_rechecks_old_sample_report_and_cached_pass_on_restart(jobs, size, wording, fixture):
    description = (gui.ROOT/f'tests/fixtures/descriptions/arrow_pair_{wording}.txt').read_text(encoding='utf-8-sig')
    uploaded = jobs.upload('neutral-bottom-arrows.jpg',
                           (gui.ROOT/f'artifacts/images_to_convert/AC0030_{size}.jpg').read_bytes())
    job = jobs.jobs[uploaded['id']]
    job['description'] = description
    job['conversion_policy'] = 'description_guided_v1'
    folder = jobs.folder(job['id'])
    output = folder/'output'
    output.mkdir()
    damaged = (gui.ROOT/'tests/fixtures'/fixture).read_bytes()
    (output/'refined.svg').write_bytes(damaged)
    (output/'refined.json').write_text(json.dumps(dict(passed=True, improved=True)))
    gui.collect_sample_result(folder, job, 0)
    assert job['quality'] == 'warning' and not job['sample_report']['passed']
    assert job['sample_report']['description_error'] == 'invalid_described_arrow_head'
    assert job['status'] == 'done' and job['result']
    (folder/'result.svg').write_bytes(damaged)
    job.update(status='done', result=True, quality='passed')
    job['description_validation_version'] = 1  # Cached under the earlier, narrower vocabulary.
    jobs.save(job)
    restored = gui.Jobs(jobs.directory)
    try:
        result = restored.snapshot(job['id'])
        assert result['quality'] == 'warning'
        assert result['status'] == 'done' and result['result']
        assert result['description_error'] == 'invalid_described_arrow_head'
        assert (folder/'result.svg').read_bytes() == damaged
    finally:
        restored.close()


def test_red_crossbar_user_description_reaches_real_gui_converter(jobs):
    from xml.etree import ElementTree as ET
    description = (gui.ROOT/'tests/fixtures/descriptions/arrow_pair_red_crossbar_user.txt').read_text(encoding='utf-8').strip()
    uploaded = jobs.upload('neutral-red-crossbar.jpg',
                           (gui.ROOT/'artifacts/images_to_convert/AC0026.jpg').read_bytes())
    started = jobs.start(uploaded['id'], description, 'quick')
    jobs.threads[-1].join(timeout=75)
    result = jobs.snapshot(started['id'])
    assert result['status'] == 'done' and result['quality'] == 'passed', result
    assert result['search_summary']['satisfactory']
    assert (jobs.folder(result['id'])/'live-preview.svg').is_file()
    root = ET.parse(jobs.folder(result['id'])/'result.svg').getroot()
    assert [e.tag.rsplit('}', 1)[-1] for e in root
            if e.tag.rsplit('}', 1)[-1] != 'defs'] == ['rect', 'polygon', 'rect', 'polygon', 'rect']


@pytest.mark.parametrize('location', ['converted_svgs/UPLOAD.svg', 'converted_svg_failed/UPLOAD.svg'])
@pytest.mark.parametrize('prefix,mixed', [('', False), ('svg:', False), ('', True)])
def test_raster_failure_diagnostics_never_become_gui_results(jobs, job, location, prefix, mixed, monkeypatch):
    folder = jobs.folder(job['id'])
    path = folder/'output'/location
    path.parent.mkdir(parents=True)
    content = (f'<{prefix}svg xmlns="http://www.w3.org/2000/svg" xmlns:svg="http://www.w3.org/2000/svg">'
               + ('<rect width="20" height="20"/>' if mixed else '')
               + f'<{prefix}image href="data:image/png;base64,AA=="/></{prefix}svg>')
    path.write_text(content)
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda *args: pytest.fail('reject before pixel scoring'))
    gui.collect_result(folder, job, 0)
    assert job['status'] == 'error' and not job['result']
    assert job['result_rejection'] == 'embedded_raster' and 'Rasterbild' in job['message']
    assert not (folder/'result.svg').exists()
    assert path.read_text() == content  # Diagnostic evidence remains available.


@pytest.mark.parametrize('quality', ['passed', 'warning'])
def test_restart_rejects_old_raster_results_even_with_cached_pixel_quality(jobs, job, quality):
    folder = jobs.folder(job['id'])
    (folder/'result.svg').write_text('<svg><image href="payload.png"/></svg>')
    job.update(status='done', result=True, quality=quality, pixel_quality={'passed': True})
    jobs.save(job)
    restored = gui.Jobs(jobs.directory).snapshot(job['id'])
    assert restored['status'] == 'error' and not restored['result']
    assert restored['result_rejection'] == 'embedded_raster'
    assert (folder/'result.svg').exists()


def test_centered_arrow_user_description_reaches_real_gui_converter(jobs):
    from xml.etree import ElementTree as ET
    description = (gui.ROOT/'tests/fixtures/descriptions/arrow_pair_centered_user.txt').read_text(encoding='utf-8').strip()
    uploaded = jobs.upload('neutral-arrow-pair.jpg',
                           (gui.ROOT/'artifacts/images_to_convert/AC0025.jpg').read_bytes())
    started = jobs.start(uploaded['id'], description, 'quick')
    jobs.threads[-1].join(timeout=75)
    result = jobs.snapshot(started['id'])
    assert result['status'] == 'done' and result['quality'] == 'passed', result
    assert result['search_summary']['satisfactory']
    folder = jobs.folder(result['id'])
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingFromCsvImpl
    assert loadDescriptionMappingFromCsvImpl(str(folder/'description.csv'))['UPLOAD'] == description
    nodes = [e for e in ET.parse(folder/'result.svg').getroot()
             if e.tag.rsplit('}', 1)[-1] != 'defs']
    assert [e.tag.rsplit('}',1)[-1] for e in nodes] == ['rect','polygon','rect','polygon','rect']


@pytest.mark.parametrize('changed', [False, True])
@pytest.mark.parametrize('identical', [False, True])
def test_unchanged_draft_is_reported_even_after_description_edit(jobs, monkeypatch, changed, identical):
    previous = jobs.upload('image.png', image_bytes())
    old = jobs.jobs[previous['id']]
    old.update(status='done', result=True, description='Ein Kreis.')
    old_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="6"/></svg>'
    (jobs.folder(old['id'])/'result.svg').write_text(old_svg)
    retry = jobs.editable(old['id'])
    retry.update(status='running', started=0, search_seed=1, use_current_svg=False,
                 catalog_background=True,
                 description='Ein Kreis in der Bildmitte.' if changed else old['description'])
    class Process:
        returncode = 0
        def wait(self, **kwargs):
            return 0
    monkeypatch.setattr(gui.subprocess, 'Popen', lambda *a, **kw: Process())
    def collect(folder, job, returncode):
        (folder/'result.svg').write_text(old_svg if identical else old_svg.replace('r="6"', 'r="5"'))
        job.update(status='done', quality='warning', result=True, message='Entwurf.')
    monkeypatch.setattr(gui, 'collect_result', collect)
    monkeypatch.setattr(gui, 'retain_best_preview', lambda *args: None)
    monkeypatch.setattr(jobs, 'publish_best', lambda *args: None)
    jobs.run(retry['id'])
    assert retry['status'] == 'done', retry
    assert retry['same_as_previous'] == identical
    assert ('denselben' in retry['message']) == identical
    assert ('Trotz geänderter Beschreibung' in retry['message']) == (identical and changed)


def test_circle_with_left_handle_never_grows_a_residual_rim_line(jobs, monkeypatch):
    from tests.test_stem_disk_runtime import DESCRIPTION
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterDescriptions import loadCatalogDescriptionMappingImpl

    catalog = loadCatalogDescriptionMappingImpl(gui.ROOT)
    assert 'AC0811' in catalog
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: catalog)

    uploaded = jobs.upload('neutrales-griffmotiv.jpg',
        (gui.ROOT/'artifacts/images_to_convert/AC0812_L.jpg').read_bytes())
    started = jobs.start(uploaded['id'], DESCRIPTION, 'quick')
    jobs.threads[-1].join(timeout=75)
    job = jobs.snapshot(started['id'])
    assert job['status'] == 'done', job
    assert job['quality'] == 'passed' and job['search_summary']['satisfactory'], job
    root = ET.parse(jobs.folder(job['id'])/'result.svg').getroot()
    tags = [node.tag.rsplit('}', 1)[-1] for node in root.iter()]
    assert tags.count('circle') == 1 and tags.count('line') == 1
    assert not any(tag in tags for tag in ('path', 'image', 'text', 'polygon'))
    circle = next(node for node in root.iter() if node.tag.endswith('circle'))
    line = next(node for node in root.iter() if node.tag.endswith('line'))
    assert line.get('y1') == line.get('y2') == circle.get('cy')


def test_plain_circle_converts_through_real_gui_worker_with_neutral_filename(jobs, monkeypatch):
    from xml.etree import ElementTree as ET

    source = gui.ROOT/'artifacts/images_to_convert/AC0800_M.jpg'
    description = 'Grauer Kreis mit grauem Rand und hellgrauem Hintergrund'
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {'NEUTRALER-KREIS': 'Zwei rote Pfeile.'})
    uploaded = jobs.upload('neutraler-kreis.jpg', source.read_bytes())
    assert uploaded['description'] == 'Zwei rote Pfeile.'
    started = jobs.start(uploaded['id'], description, 'quick')
    jobs.threads[-1].join(timeout=75)
    job = jobs.snapshot(started['id'])
    assert job['status'] == 'done', job.get('log')
    assert job['quality'] == 'passed' and job['search_summary']['satisfactory'], job
    assert job['description'] == description
    folder = jobs.folder(job['id'])
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingFromCsvImpl
    assert loadDescriptionMappingFromCsvImpl(str(folder/'description.csv'))['UPLOAD'] == description
    assert 'status=non_composite_raster_plain_disk' in '\n'.join(
        path.read_text(encoding='utf-8') for path in (folder/'output').rglob('*validation*.log'))
    root = ET.parse(folder/'result.svg').getroot()
    assert [node.tag.rsplit('}', 1)[-1] for node in root.iter()] == ['svg', 'rect', 'circle']


def test_unedited_user_description_converts_through_real_gui_worker(jobs):
    from pathlib import Path
    from xml.etree import ElementTree as ET

    root = Path(__file__).resolve().parents[1]
    description = (root/'tests/fixtures/descriptions/crossed_gradient_panel_user.txt').read_text(encoding='utf-8').strip()
    uploaded = jobs.upload('neutrales-motiv.jpg', (root/'artifacts/images_to_convert/AC0110_L.jpg').read_bytes())
    started = jobs.start(uploaded['id'],description,'quick')
    jobs.threads[-1].join(timeout=75)
    job = jobs.snapshot(started['id'])
    assert job['status'] == 'done', job.get('log')
    assert job['quality'] == 'passed' and job['search_summary']['satisfactory'], job
    assert job['description'] == description
    assert job['project_save']['status'] == 'saved'
    assert gui.Path(job['project_save']['path']).is_file()
    folder = jobs.folder(job['id'])
    record = json.loads((folder/'output/reports/conversion_result_map.json').read_text())['UPLOAD.png']
    assert 'raster_crossed_gradient_panel_v1' in record['params']
    svg = ET.parse(folder/'result.svg')
    group = svg.getroot().find('{http://www.w3.org/2000/svg}g')
    assert len(group.findall('{http://www.w3.org/2000/svg}line')) == 2
    assert group.find('{http://www.w3.org/2000/svg}rect') is not None


def image_bytes(mode="RGB", color="white", size=(32, 24)):
    buffer = io.BytesIO()
    Image.new(mode, size, color).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.parametrize('reuse_sample',[False,True])
def test_hollow_diagonal_and_diamond_survive_fresh_and_sample_gui_paths(jobs,reuse_sample):
    from tests.test_hollow_cross_panel_runtime import DESCRIPTION,drawing
    from src.iCCModules.imageCompositeConverterHollowCrossPanel import validate_hollow_cross_panel
    from tools.run_plan_b_variations import render
    from PIL import Image
    buffer = io.BytesIO()
    Image.fromarray(render(drawing(),60,400)[:, :, ::-1]).save(buffer,format='PNG')
    uploaded = jobs.upload('neutrales-diagonalmotiv.png',buffer.getvalue())
    if reuse_sample:
        jobs.attach_sample(uploaded['id'],'old.svg',drawing(diamond=False,slit=False).encode())
    started = jobs.start(uploaded['id'],DESCRIPTION,'quick',seed=34,use_current_svg=reuse_sample)
    jobs.threads[-1].join(timeout=60)
    job = jobs.snapshot(started['id'])
    assert job['status'] == 'done',job
    assert job['quality'] == 'passed',job
    folder = jobs.folder(job['id'])
    validate_hollow_cross_panel((folder/'result.svg').read_text(encoding='utf-8'))
    assert job['pixel_quality']['passed']
    if reuse_sample:
        # The sample worker can now reconstruct the whole native scene itself;
        # a second recovery worker is no longer necessary to prove the result.
        assert job['sample_report']['passed']
        assert not job['sample_report']['description_error']


@pytest.fixture
def jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(gui, "catalog_descriptions", lambda: {"AC1234": "Ein blauer Kreis."})
    manager = gui.Jobs(tmp_path / "jobs")
    manager.project_directory = tmp_path / 'project'
    yield manager
    manager.close()


@pytest.fixture
def job(jobs):
    uploaded = jobs.upload("Mein Bild mit Umlaut ä.jpg", image_bytes())
    return jobs.jobs[uploaded["id"]]


def test_upload_normalizes_image_and_finds_family_description(jobs):
    job = jobs.upload("../../AC1234_L.jpg", image_bytes("RGBA", (255, 0, 0, 0)))
    assert job["name"] == "AC1234_L.jpg"
    assert job["description"] == "Ein blauer Kreis."
    with Image.open(jobs.folder(job["id"]) / "source.png") as image:
        assert image.size == (32, 24)
        assert image.mode == "RGB"
        assert image.getpixel((0, 0)) == (255, 255, 255)
    assert jobs.snapshot(job["id"])["status"] == "ready"


def test_rejects_corrupt_unsupported_and_oversized_inputs(jobs, monkeypatch):
    with pytest.raises(gui.RequestError):
        jobs.upload("bad.png", b"not an image")
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
    with pytest.raises(gui.RequestError):
        jobs.upload("bad.svg", svg)
    monkeypatch.setattr(gui, "MAX_PIXELS", 10)
    with pytest.raises(gui.RequestError, match="Megapixel"):
        jobs.upload("big.png", image_bytes())
    assert jobs.jobs == {}


@pytest.mark.parametrize('animated', [False, True])
def test_gif_upload_uses_first_frame_and_white_transparency(jobs, animated):
    buffer = io.BytesIO()
    first = Image.new('RGBA', (32, 24), (0, 0, 0, 0))
    first.paste((255, 0, 0, 255), (8, 6, 24, 18))
    first.save(buffer, 'GIF', save_all=animated,
               append_images=[Image.new('RGBA', first.size, 'blue')] if animated else [])
    job = jobs.upload('catalog.gif', buffer.getvalue())
    assert job['name'] == 'catalog.gif'
    assert job['status'] == 'ready'
    with Image.open(jobs.folder(job['id'])/'source.png') as image:
        assert image.format == 'PNG'
        assert image.mode == 'RGB'
        assert image.size == first.size
        assert image.getpixel((0, 0)) == (255, 255, 255)
        assert image.getpixel((16, 12)) == (255, 0, 0)


def test_exif_orientation_is_applied(jobs):
    buffer = io.BytesIO()
    image = Image.new("RGB", (12, 8), "blue")
    exif = image.getexif()
    exif[274] = 6
    image.save(buffer, "JPEG", exif=exif)
    job = jobs.upload("phone.jpg", buffer.getvalue())
    assert (job["width"], job["height"]) == (8, 12)


def test_description_required_and_only_one_conversion_at_a_time(jobs):
    first = jobs.upload("first.png", image_bytes())
    second = jobs.upload("second.png", image_bytes())
    with pytest.raises(gui.RequestError, match="Bildbeschreibung"):
        jobs.start(first["id"], "  ", "quick")
    jobs.jobs[first["id"]]["status"] = "running"
    with pytest.raises(gui.RequestError) as exc:
        jobs.start(second["id"], "Ein Kreis", "quick")
    assert exc.value.status == 409
    jobs.jobs[first["id"]]["status"] = "ready"


def test_completed_background_retry_uses_foreground_slot(jobs, monkeypatch):
    previous = jobs.upload('background.png', image_bytes())
    jobs.jobs[previous['id']].update(status='done', catalog_background=True)
    monkeypatch.setattr(jobs, 'run', lambda job_id:None)
    retry = jobs.start(previous['id'], 'Ein Kreis.', 'quick')
    assert retry['id'] != previous['id']
    assert not retry['catalog_background']
    assert jobs.jobs[previous['id']]['catalog_background']
    assert jobs.busy() and not jobs.busy(background=True)


@pytest.mark.parametrize('background_first', [False, True])
def test_http_manual_conversion_runs_alongside_background(jobs, monkeypatch, background_first):
    from http.client import HTTPConnection
    import threading

    release = threading.Event()
    entered = {lane: threading.Event() for lane in (False, True)}

    def run(job_id):
        entered[jobs.jobs[job_id]['catalog_background']].set()
        release.wait(10)

    monkeypatch.setattr(jobs, 'run', run)
    manual = jobs.upload('manual.png', image_bytes())
    background = jobs.upload('background.png', image_bytes())
    server = gui.GuiServer(('127.0.0.1', 0), jobs)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def request(path, payload=None):
        connection = HTTPConnection(*server.server_address, timeout=5)
        try:
            connection.request('POST' if payload is not None else 'GET', path,
                               body=json.dumps(payload) if payload is not None else None,
                               headers={'X-ImageConverter': '1'})
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    try:
        assert request('/api/config')[1]['parallel_background_conversion']
        assert request('/api/config')[1]['editable_search_seed']
        assert request('/api/config')[1]['primitive_exploration'] is False
        for lane in (background_first, not background_first):
            if lane:
                jobs.start(background['id'], 'Ein Kreis.', 'quick', background=True)
            else:
                status, result = request(f"/api/jobs/{manual['id']}/start",
                                         dict(description='Ein Kreis.', profile='quick', seed='18446744073709551615'))
                assert status == 200, result
                assert result['search_seed'] == '18446744073709551615'
                assert jobs.jobs[result['id']]['search_seed'] == 2**64-1
            assert entered[lane].wait(5)
        assert jobs.busy() and jobs.busy(background=True)
        # Background history must not push manual jobs out of the 20-item window.
        for _ in range(22):
            archived = jobs.upload('old-background.png', image_bytes())
            jobs.jobs[archived['id']].update(status='done', catalog_background=True)
        status, history = request('/api/jobs?scope=foreground')
        assert status == 200 and [job['id'] for job in history] == [manual['id']]
        next_job = jobs.upload('second.png', image_bytes())
        assert request(f"/api/jobs/{next_job['id']}/start",
                       dict(description='Ein Kreis.', profile='quick'))[0] == 409
        assert request(f"/api/jobs/{manual['id']}/cancel", {})[0] == 200
        assert jobs.snapshot(background['id'])['status'] == 'running'
    finally:
        release.set()
        for worker in jobs.threads:
            worker.join(5)
        server.shutdown()
        thread.join(5)
        server.server_close()


@pytest.mark.parametrize('background', [False, True])
def test_slot_stays_reserved_until_process_cleanup(jobs, monkeypatch, background):
    previous = jobs.upload('previous.png', image_bytes())
    jobs.jobs[previous['id']].update(status='cancelled', catalog_background=background)
    jobs.processes[previous['id']] = object()
    next_job = jobs.upload('next.png', image_bytes())
    try:
        with pytest.raises(gui.RequestError) as exc:
            jobs.start(next_job['id'], 'Ein Kreis.', 'quick', background=background)
        assert exc.value.status == 409
        assert jobs.jobs[next_job['id']]['status'] == 'ready'
    finally:
        jobs.processes.pop(previous['id'])


@pytest.mark.parametrize("filename,returncode,failures,quality", [
    ("converted_svgs/UPLOAD.svg", 0, False, "passed"),
    ("converted_svgs/Failed_UPLOAD.svg", 0, False, "warning"),
    ("converted_svg_failed/Failed_UPLOAD.svg", 1, True, "warning"),
    ("converted_svgs/UPLOAD.svg", 0, True, "warning"),
    ("converted_svgs/UPLOAD.svg", 1, False, "warning"),
])
def test_result_quality_uses_cli_failures_and_failed_svg_names(jobs, job, filename, returncode, failures, quality):
    job['description'] = 'Ein Kreis.'
    folder = jobs.folder(job["id"])
    svg = folder / "output" / filename
    svg.parent.mkdir(parents=True)
    content = '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="7" fill="#225599"/></svg>'
    svg.write_text(content)
    from src.imageConverterSample import render_svg
    Image.fromarray(render_svg(content, 32, 24)).save(folder/'source.png')
    report = folder / "output" / "reports" / "batch_failure_summary.csv"
    report.parent.mkdir()
    report.write_text("filename;status\n" + ("UPLOAD.png;failed\n" if failures else ""))
    gui.collect_result(folder, job, returncode)
    assert job["quality"] == quality
    assert job["result"] is True
    assert (folder / "source.png").exists()
    assert (folder / "result.svg").read_bytes() == svg.read_bytes()


def test_pixel_pass_without_model_confirmation_remains_a_draft(jobs, job):
    job['description'] = 'Ein Kreis.'
    folder = jobs.folder(job['id'])
    output = folder/'output'
    (output/'converted_svgs').mkdir(parents=True)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="7" fill="#225599"/></svg>'
    (output/'converted_svgs/UPLOAD.svg').write_text(svg)
    from src.imageConverterSample import render_svg
    Image.fromarray(render_svg(svg, 32, 24)).save(folder/'source.png')
    (output/'search').mkdir()
    event = dict(event='image_search_finished', candidate_evaluations=1400, satisfactory=False,
                 stop_reason='supported_models_exhausted', elapsed_seconds=30.2, minimum_seconds=30.)
    (output/'search/progress.jsonl').write_text(json.dumps(event)+'\n')
    gui.collect_result(folder, job, 0)
    assert job['pixel_quality']['passed'] and job['quality'] == 'warning'
    assert job['geometric_draft']
    assert 'Pixelprüfung bestanden' in job['message'] and 'noch offen' in job['message']
    assert job['search_summary']['elapsed_seconds'] == 30.2


@pytest.mark.parametrize('shape', ['<rect width="32" height="24" fill="white"/>',
                                  '<rect x="-20" y="-20" width="5" height="5" fill="black"/>'])
def test_successful_cli_cannot_publish_blank_or_off_canvas_svg(jobs, job, shape):
    folder = jobs.folder(job['id'])
    from PIL import ImageDraw
    source = Image.new('RGB', (32, 24), 'white')
    ImageDraw.Draw(source).rectangle((14, 10, 16, 12), fill='#445599')
    source.save(folder/'source.png')
    path = folder/'output/converted_svgs/UPLOAD.svg'
    path.parent.mkdir(parents=True)
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24">'+shape+'</svg>')
    gui.collect_result(folder, job, 0)
    assert job['quality'] == 'warning'
    assert not job['pixel_quality']['passed']
    if not job['pixel_quality']['output_foreground_pixels']:
        assert job['pixel_quality']['normalized_mse'] < .01
    assert job['status'] == 'error' and not job['result']


def test_last_submitted_description_is_reused_by_image_content(jobs, monkeypatch):
    monkeypatch.setattr(jobs, 'run', lambda job_id: None)
    content = image_bytes(color='#405060')
    first = jobs.upload('catalog-name.png', content)
    submitted = jobs.start(first['id'], 'Mein korrigierter Text.\nEin Quadrat oben.', 'quick')
    jobs.cancel(submitted['id'])
    repeated = jobs.upload('neutral-name.png', content)
    assert repeated['description'] == 'Mein korrigierter Text.\nEin Quadrat oben.'
    assert repeated['description_origin'] == 'user'
    other = jobs.upload('catalog-name.png', image_bytes(color='#304050'))
    assert other['description'] == ''


def test_primary_catalog_table_beats_stale_secondary_image_alias(tmp_path, monkeypatch):
    from xml.etree import ElementTree as ET
    monkeypatch.setattr(gui, 'ROOT', tmp_path)
    for folder, text, image in [('images_to_convert','Korrigierte Beschreibung.',False),
                                ('descriptions','Veraltete Beschreibung.',True)]:
        path = tmp_path/'artifacts'/folder/'Finale_Wurzelformen_V3.xml'
        path.parent.mkdir(parents=True)
        root = ET.Element('root')
        entry = ET.SubElement(root,'entry',key='AA0010')
        ET.SubElement(entry,'beschreibung').text = text
        if image:
            ET.SubElement(ET.SubElement(entry,'bilder'),'bild').text = 'AA0010.jpg'
        ET.ElementTree(root).write(path,encoding='utf-8')
    manager = gui.Jobs(tmp_path/'jobs')
    try:
        assert manager.upload('AA0010.jpg',image_bytes())['description']=='Korrigierte Beschreibung.'
        primary = tmp_path/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'
        primary.write_text(primary.read_text().replace('Korrigierte','Neu korrigierte'),encoding='utf-8')
        assert manager.upload('AA0010.jpg',image_bytes())['description']=='Neu korrigierte Beschreibung.'
        primary.unlink()
        assert manager.upload('AA0010.jpg',image_bytes())['description']=='Veraltete Beschreibung.'
    finally:
        manager.close()


def test_unchanged_catalog_submission_does_not_pin_old_text_as_user_correction(jobs,monkeypatch):
    mapping = {'AC1234':'Alter Katalogtext.'}
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:dict(mapping))
    monkeypatch.setattr(jobs,'run',lambda job_id:None)
    uploaded = jobs.upload('AC1234.jpg',image_bytes())
    started = jobs.start(uploaded['id'],uploaded['description'],'quick')
    assert started['description_origin']=='catalog'
    jobs.cancel(started['id'])
    mapping['AC1234']='Korrigierter Katalogtext.'
    reloaded = jobs.upload('AC1234.jpg',image_bytes())
    assert reloaded['description']=='Korrigierter Katalogtext.'
    mapping['AC1234']='Nochmals korrigierter Text.'
    assert jobs.snapshot(reloaded['id'])['description']=='Nochmals korrigierter Text.'
    assert jobs.snapshot(started['id'])['description']=='Alter Katalogtext.'


def test_reference_descriptions_reload_at_worker_start(jobs,job,monkeypatch):
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingFromCsvImpl
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{'AC1234':'Korrigierte Referenz.'})
    job.update(description='Wie AC1234, jedoch rot.',profile='quick',status='running',
               started=0,search_seed=2**64-1)
    def capture(command,**kwargs):
        assert command[command.index('--search-seed')+1] == '18446744073709551615'
        assert gui.Path(command[command.index('--form-memory')+1]) == jobs.directory/'form-history.sqlite3'
        descriptions = loadDescriptionMappingFromCsvImpl(command[command.index('--descriptions-path')+1])
        assert descriptions['AC1234']=='Korrigierte Referenz.'
        assert descriptions['UPLOAD']=='Wie AC1234, jedoch rot.'
        raise OSError('Captured converter input')
    monkeypatch.setattr(gui.subprocess,'Popen',capture)
    jobs.run(job['id'])
    assert 'Captured converter input' in jobs.snapshot(job['id'])['message']


@pytest.mark.parametrize('profile,seconds',[('explore5',300),('explore10',600)])
def test_disabled_free_search_profiles_do_not_launch_cli(jobs,job,monkeypatch,profile,seconds):
    # These historical profiles are disabled, including restored queued jobs.
    job.update(description='Ein Kreis.',profile=profile,status='running',started=0,search_seed=123)
    def forbidden(*args, **kwargs):
        pytest.fail('Disabled pure search must never launch the CLI')
    monkeypatch.setattr(gui.subprocess, 'Popen', forbidden)
    jobs.run(job['id'])
    result = jobs.snapshot(job['id'])
    assert result['status'] == 'error'
    assert 'deaktiviert' in result['message']


def test_disabled_free_search_rejects_new_job_before_launch(jobs,job,monkeypatch):
    monkeypatch.setattr(jobs, 'run', lambda job_id: pytest.fail('Disabled profile launched'))
    with pytest.raises(gui.RequestError, match='deaktiviert'):
        jobs.start(job['id'],'Ein Kreis mit Schrift "M".','explore5')
    assert not jobs.threads


def test_free_search_completion_does_not_rescan_every_rendered_attempt(jobs,job,monkeypatch):
    from src.imageConverterPreview import AttemptJournal
    job.update(profile='explore5',description='Ein Kreis.')
    def forbidden(*args,**kwargs):
        pytest.fail('The population engine already retains its best valid draft')
    monkeypatch.setattr(AttemptJournal,'best',forbidden)
    gui.retain_best_preview(jobs.folder(job['id']),job)


def test_no_svg_is_an_error_even_with_zero_cli_exit(jobs, job):
    gui.collect_result(jobs.folder(job["id"]), job, 0)
    assert job["status"] == "error"
    assert job["result"] is False


def test_catalog_references_and_multiline_user_text_reach_the_converter(tmp_path):
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingFromCsvImpl

    path = tmp_path / "description.csv"
    description = 'Wie AC1234, jedoch rot.\nBeschriftung: "M"; weisser Hintergrund.'
    gui.write_description_table(path, description, {"AC1234": "Ein blauer Kreis."})
    parsed = loadDescriptionMappingFromCsvImpl(str(path))
    assert parsed["UPLOAD"] == description
    assert parsed["AC1234"] == "Ein blauer Kreis."


def test_save_as_proposes_original_name_and_preserves_svg(jobs, job, monkeypatch, tmp_path):
    source = jobs.folder(job["id"]) / "result.svg"
    source.write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    job["result"] = True
    target = tmp_path / "Anderer Name.svg"

    def dialog(path, suggested, initial_directory):
        assert path != source
        assert path.read_bytes() == source.read_bytes()
        assert suggested == "Mein Bild mit Umlaut ä.svg"
        assert initial_directory == ''
        target.write_bytes(path.read_bytes())
        return {"saved": True, "path": str(target)}

    monkeypatch.setattr(gui, "save_svg_dialog", dialog)
    result = jobs.save_as(job["id"])
    assert result == {"saved": True, "path": str(target)}
    assert target.read_bytes() == source.read_bytes()


def test_cancelled_save_keeps_result_and_releases_dialog_lock(jobs, job, monkeypatch):
    source = jobs.folder(job["id"]) / "result.svg"
    content = '<svg xmlns="http://www.w3.org/2000/svg"/>'
    source.write_text(content)
    job["result"] = True
    monkeypatch.setattr(gui, "save_svg_dialog", lambda *args: {"saved": False})
    assert jobs.save_as(job["id"]) == {"saved": False}
    assert source.read_text() == content
    assert jobs.save_as(job["id"]) == {"saved": False}
    jobs.save_lock.acquire()
    try:
        with pytest.raises(gui.RequestError) as exc:
            jobs.save_as(job["id"])
        assert exc.value.status == 409
    finally:
        jobs.save_lock.release()


def test_save_requires_an_existing_result(jobs):
    uploaded = jobs.upload("Bild.png", image_bytes())
    with pytest.raises(gui.RequestError) as exc:
        jobs.save_as(uploaded["id"])
    assert exc.value.status == 404


@pytest.mark.parametrize('status', ['running', 'cancelled', 'timeout', 'interrupted', 'error'])
def test_manual_save_keeps_live_draft_stable_without_accepting_it(jobs, job, monkeypatch, tmp_path, status):
    folder = jobs.folder(job['id'])
    content = '<svg xmlns="http://www.w3.org/2000/svg"><circle r="7"/></svg>'
    preview = folder/'live-preview.svg'
    preview.write_text(content, encoding='utf-8')
    job.update(status=status, started=gui.time.time(), result=False, quality='warning')
    snapshot = jobs.snapshot(job['id'])
    assert snapshot['export_available'] and snapshot['export_draft']
    target = tmp_path/'chosen.svg'
    def dialog(path, *args):
        # A new search observation must not replace the user's chosen version
        # while the native file dialog is still open.
        preview.write_text(content.replace('7', '8'), encoding='utf-8')
        assert path.read_text(encoding='utf-8') == content
        target.write_bytes(path.read_bytes())
        return dict(saved=True, path=str(target))
    monkeypatch.setattr(gui, 'save_svg_dialog', dialog)
    assert jobs.save_as(job['id'])['saved']
    assert target.read_text(encoding='utf-8') == content
    assert job['status'] == status and not job['result'] and job['quality'] == 'warning'
    assert not list(folder.glob('export-*'))
    assert not jobs.project_svg(job).exists()


@pytest.mark.parametrize('relative', ['output/converted_svgs/UPLOAD.svg', 'output/refined.svg'])
def test_missing_described_object_allows_manual_export(jobs, job, monkeypatch, relative):
    folder = jobs.folder(job['id'])
    candidate = folder/relative
    candidate.parent.mkdir(parents=True, exist_ok=True)
    content = '<svg xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="7"/></svg>'
    candidate.write_text(content, encoding='utf-8')
    job['description'] = 'Zwei Kreise.'
    assert gui.reject_description_result(candidate, job)
    assert not job['result']
    assert jobs.snapshot(job['id'])['export_available']
    def dialog(path, *args):
        assert path.read_text(encoding='utf-8') == content
        return dict(saved=False)
    monkeypatch.setattr(gui, 'save_svg_dialog', dialog)
    assert jobs.save_as(job['id']) == dict(saved=False)
    assert not job['result'] and job['result_rejection'] == 'description_inventory'


@pytest.mark.parametrize('content', ['broken XML',
    '<svg xmlns="http://www.w3.org/2000/svg"><image href="data:image/png;base64,AA"/></svg>'])
def test_manual_export_requires_a_native_svg(jobs, job, content):
    (jobs.folder(job['id'])/'live-preview.svg').write_text(content)
    assert not jobs.snapshot(job['id'])['export_available']
    with pytest.raises(gui.RequestError) as exc:
        jobs.save_as(job['id'])
    assert exc.value.status == 404


def test_manual_export_recovers_best_rejected_journal_draft_once(jobs, job, monkeypatch):
    from src.imageConverterPreview import AttemptJournal
    folder = jobs.folder(job['id'])
    job.update(status='error', result=False, quality='unknown', description='Zwei Kreise.')
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="7"/></svg>'
    journal = AttemptJournal(folder)
    journal.append(svg.replace('10', '5'), 200)
    journal.append(svg, 100)
    assert jobs.snapshot(job['id'])['export_available']
    assert jobs.export_file(job['id']).read_text(encoding='utf-8') == svg
    def forbidden(*args, **kwargs):
        pytest.fail('The historical journal should only be scanned once')
    monkeypatch.setattr(AttemptJournal, 'best', forbidden)
    assert jobs.snapshot(job['id'])['export_draft']
    assert not job['result'] and job['quality'] == 'unknown'


def stub_export_approval(monkeypatch):
    """Handoff transport tests use an already measured export, not a grammar fixture."""
    import src.imageConverterQualityStatus as quality_status
    monkeypatch.setattr(quality_status, 'export_evidence', lambda *a, **kw:
        dict(status='passed', description_contract=dict(overall_approval=True)))


def finished_svg(jobs, job, color='#225599'):
    from src.imageConverterSample import render_svg
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="7" fill="{color}"/></svg>'
    folder = jobs.folder(job['id'])
    (folder / 'result.svg').write_text(svg, encoding='utf-8')
    Image.fromarray(render_svg(svg, 32, 24)).save(folder / 'source.png')
    job.update(status='done', result=True, quality='passed', description='Ein blauer Kreis auf weissem Hintergrund.')
    return svg


def test_project_save_remeasures_versions_preserves_best_and_backs_up(jobs, job):
    svg = finished_svg(jobs, job)
    jobs.publish_best(job['id'])
    target = gui.Path(job['project_save']['path'])
    assert target.read_text(encoding='utf-8') == svg
    assert job['project_save']['status'] == 'saved'
    jobs.publish_best(job['id'])
    assert job['project_save']['status'] == 'unchanged'

    worse = svg.replace('#225599', '#265599')
    (jobs.folder(job['id']) / 'result.svg').write_text(worse, encoding='utf-8')
    jobs.publish_best(job['id'])
    assert target.read_text(encoding='utf-8') == svg
    assert job['project_save']['status'] == 'unchanged'

    target.write_text(worse, encoding='utf-8')
    (jobs.folder(job['id']) / 'result.svg').write_text(svg, encoding='utf-8')
    jobs.publish_best(job['id'])
    assert job['project_save']['status'] == 'saved'
    backups = list((jobs.project_directory / 'gui_history').glob('*/*.svg'))
    assert len(backups) == 1 and backups[0].read_text(encoding='utf-8') == worse
    assert target.read_text(encoding='utf-8') == svg


def test_project_save_preserves_draft_label_and_rejects_blank_false_passes(jobs, job):
    finished_svg(jobs, job)
    job['quality'] = 'warning'
    jobs.publish_best(job['id'])
    target = gui.Path(job['project_save']['path'])
    saved = target.read_bytes()
    assert job['project_save']['quality']=='warning'
    job['quality'] = 'passed'
    (jobs.folder(job['id']) / 'result.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>')
    jobs.publish_best(job['id'])
    assert target.read_bytes()==saved
    assert job['project_save']['status'] == 'skipped'


def test_picker_locations_are_separate_persistent_and_cancel_keeps_selection(jobs, job, tmp_path, monkeypatch):
    image_folder, svg_folder = tmp_path / 'images', tmp_path / 'vectors'
    image_folder.mkdir(); svg_folder.mkdir()
    image = image_folder / 'image.png'
    image.write_bytes(image_bytes())
    svg = svg_folder / 'sample.svg'
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><circle cx="16" cy="12" r="7"/></svg>')
    calls = []
    def dialog(kind, initial):
        calls.append((kind, initial))
        return dict(selected=True, path=str(image if kind == 'image' else svg))
    monkeypatch.setattr(gui, 'open_file_dialog', dialog)
    selected = jobs.pick(dict(kind='image'))
    assert selected['job']['name'] == 'image.png'
    assert jobs.pick(dict(kind='sample', job_id=job['id']))['job']['sample']
    assert jobs.pick(dict(kind='workbench'))['svg'] == svg.read_text()
    restored = gui.Jobs(jobs.directory)
    assert restored.dialog_locations == dict(image=str(image_folder), sample=str(svg_folder), workbench=str(svg_folder))
    restored.pick(dict(kind='image'))
    assert calls[-1] == ('image', str(image_folder))
    monkeypatch.setattr(gui, 'open_file_dialog', lambda *args: dict(selected=False))
    before = dict(restored.dialog_locations)
    assert restored.pick(dict(kind='sample', job_id=job['id'])) == dict(selected=False)
    assert restored.dialog_locations == before
    assert restored.snapshot(job['id'])['sample']
    with pytest.raises(gui.RequestError):
        restored.pick(dict(kind='arbitrary', path=str(image)))
    restored.close()


def test_conversion_handoff_prepares_exact_svg_description_and_reuses_run(jobs, job, monkeypatch):
    stub_export_approval(monkeypatch)
    svg = finished_svg(jobs, job)
    workbench = gui.Workbench(jobs)
    report = workbench.from_job(job['id'])
    assert report['status'] == 'prepared' and len(report['cases']) == 17
    assert report['source_description'] == job['description']
    assert report['source_job_id'] == job['id']
    saved = json.loads((workbench.folder(report['id']) / 'report.json').read_text(encoding='utf-8'))
    assert type(saved['seed']) is int
    assert (workbench.folder(report['id']) / 'source.svg').read_text(encoding='utf-8') == svg
    assert workbench.from_job(job['id'])['id'] == report['id']
    assert gui.Jobs(jobs.directory).snapshot(job['id'])['workbench_id'] == report['id']
    job['quality'] = 'warning'
    with pytest.raises(gui.RequestError) as error:
        workbench.from_job(job['id'])
    assert error.value.status == 409


def test_plan_b_handoff_uses_editor_description_instead_of_cached_task(jobs, job, monkeypatch):
    stub_export_approval(monkeypatch)
    finished_svg(jobs, job)
    workbench = gui.Workbench(jobs)
    original = workbench.from_job(job['id'])
    folder = workbench.folder(original['id'])
    previous = (folder / 'report.json').read_bytes()
    updated = 'Ein grauer Kreis mit einem Rand im Vordergrund.'
    fresh = workbench.from_job(job['id'], dict(description=updated))
    assert fresh['id'] != original['id']
    assert fresh['source_description'] == updated
    assert all(case['description'].startswith(updated) for case in fresh['cases'])
    assert workbench.from_job(job['id'], dict(description=updated))['id'] == fresh['id']
    assert (folder / 'report.json').read_bytes() == previous
    assert jobs.snapshot(job['id'])['description'] == job['description']
    with pytest.raises(gui.RequestError):
        workbench.from_job(job['id'], dict(description=''))


def test_restart_recovers_result_and_marks_unfinished_jobs(jobs, job):
    job.update(status="running", started=0)
    jobs.save(job)
    restored = gui.Jobs(jobs.directory)
    assert restored.snapshot(job["id"])["status"] == "interrupted"
    assert restored.snapshot(job["id"])["description"] == job["description"]
    job["status"] = "ready"


def test_restart_caches_rejected_recovery_check_until_validation_changes(jobs, job, monkeypatch):
    folder = jobs.folder(job['id'])
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>'
    (folder/'result.svg').write_text(svg, encoding='utf-8')
    (folder/'recovery.svg').write_text(svg, encoding='utf-8')
    job.update(status='done', result=True, recovery=True, quality='warning',
               description_validation_version=gui.DESCRIPTION_VALIDATION_VERSION-1)
    jobs.save(job)
    checks = []
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda source, result:
                        dict(passed=True, observed_foreground_pixels=100, output_foreground_pixels=100))
    def reject_candidate(result, description):
        checks.append(result.name)
        return 'unexpected_described_objects'
    monkeypatch.setattr(gui, 'result_description_error', reject_candidate)

    for expected_checks in (1, 1):
        restored = gui.Jobs(jobs.directory)
        try:
            result = restored.snapshot(job['id'])
            assert result['quality'] == 'warning'
            assert result['recovery_validation_version'] == gui.DESCRIPTION_VALIDATION_VERSION
            # A rejected candidate must not certify the retained result.
            assert result['description_validation_version'] != gui.DESCRIPTION_VALIDATION_VERSION
            assert len(checks) == expected_checks
            assert (folder/'result.svg').read_text(encoding='utf-8') == svg
        finally:
            restored.close()

    monkeypatch.setattr(gui, 'DESCRIPTION_VALIDATION_VERSION', gui.DESCRIPTION_VALIDATION_VERSION+1)
    restored = gui.Jobs(jobs.directory)
    restored.close()
    assert len(checks) == 2


def test_restart_rechecks_a_false_positive_blank_result(jobs, job):
    from PIL import ImageDraw
    folder = jobs.folder(job['id'])
    image = Image.new('RGB', (32, 24), 'white')
    ImageDraw.Draw(image).rectangle((6, 5, 20, 18), fill='black')
    image.save(folder/'source.png')
    (folder/'result.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"/>')
    job.update(status='done', quality='passed', result=True)
    jobs.save(job)
    restored = gui.Jobs(jobs.directory).snapshot(job['id'])
    assert restored['status'] == 'error' and not restored['result']
    assert restored['quality'] == 'warning'


def test_retry_keeps_previous_result_and_original(jobs, monkeypatch):
    uploaded = jobs.upload("image.png", image_bytes())
    old = jobs.jobs[uploaded["id"]]
    old.update(status="done", result=True)
    result = jobs.folder(old["id"]) / "result.svg"
    result.write_text("previous result")
    monkeypatch.setattr(jobs, "run", lambda job_id: None)
    retry = jobs.start(old["id"], "Ein Kreis", "quick")
    assert retry["id"] != old["id"]
    assert retry["result"] is False
    assert result.read_text() == "previous result"
    assert (jobs.folder(retry["id"]) / "source.png").read_bytes() == (jobs.folder(old["id"]) / "source.png").read_bytes()
    jobs.cancel(retry["id"])


def test_each_explicit_gui_attempt_gets_a_fresh_saved_search_seed(jobs, monkeypatch):
    from itertools import count
    monkeypatch.setattr(jobs, 'run', lambda job_id: None)
    seeds = count(1001)
    monkeypatch.setattr(gui.secrets, 'randbits', lambda _: next(seeds))
    uploaded = jobs.upload('image.png', image_bytes())
    first = jobs.start(uploaded['id'], 'Ein Kreis', 'quick')
    jobs.cancel(first['id'])
    retry = jobs.start(first['id'], 'Ein Kreis', 'quick')
    assert first['search_seed'] != retry['search_seed']
    assert retry['previous_job_id'] == first['id']
    saved = json.loads((jobs.folder(retry['id'])/'job.json').read_text(encoding='utf-8'))
    assert saved['search_seed'] == int(retry['search_seed'])
    jobs.cancel(retry['id'])


@pytest.mark.parametrize('seed', ['0', '9007199254740993', '18446744073709551615', 42])
def test_manual_search_seed_is_exact_saved_and_reusable(jobs, monkeypatch, seed):
    monkeypatch.setattr(jobs, 'run', lambda job_id: None)
    uploaded = jobs.upload('seed.png', image_bytes())
    assert uploaded['search_seed'].isdigit()
    assert 0 <= int(uploaded['search_seed']) < 2**64
    assert jobs.snapshot(uploaded['id'])['search_seed'] == uploaded['search_seed']
    first = jobs.start(uploaded['id'], 'Ein Kreis.', 'quick', seed=seed)
    assert first['search_seed'] == str(seed)
    jobs.cancel(first['id'])
    retry = jobs.start(first['id'], 'Ein Kreis.', 'quick', seed=first['search_seed'])
    assert retry['search_seed'] == first['search_seed']
    saved = json.loads((jobs.folder(retry['id'])/'job.json').read_text(encoding='utf-8'))
    assert type(saved['search_seed']) is int and saved['search_seed'] == int(seed)
    jobs.cancel(retry['id'])
    restored = gui.Jobs(jobs.directory)
    try:
        assert restored.snapshot(retry['id'])['search_seed'] == str(seed)
    finally:
        restored.close()


@pytest.mark.parametrize('seed', ['', '-1', '1.2', '1e3', ' 42 ', 'abc',
                                 '18446744073709551616', -1, 1.5, True, [], {}])
def test_invalid_search_seed_rejected_before_start(jobs, seed):
    uploaded = jobs.upload('seed.png', image_bytes())
    with pytest.raises(gui.RequestError, match='Seed'):
        jobs.start(uploaded['id'], 'Ein Kreis.', 'quick', seed=seed)
    assert jobs.jobs[uploaded['id']]['status'] == 'ready'
    assert not jobs.threads


def test_legacy_ready_job_gets_one_persistent_seed(jobs):
    uploaded = jobs.upload('legacy.png', image_bytes())
    del jobs.jobs[uploaded['id']]['search_seed']
    first = jobs.snapshot(uploaded['id'])['search_seed']
    assert jobs.snapshot(uploaded['id'])['search_seed'] == first
    assert json.loads((jobs.folder(uploaded['id'])/'job.json').read_text())['search_seed'] == int(first)


@pytest.mark.parametrize('evaluations', [0, 123])
def test_draft_reports_whether_additional_model_search_actually_ran(jobs, job, monkeypatch, evaluations):
    job['description'] = 'Ein Kreis.'
    folder = jobs.folder(job['id'])
    output = folder/'output'
    (output/'converted_svgs').mkdir(parents=True)
    (output/'converted_svgs'/'UPLOAD.svg').write_text(
        '<svg width="32" height="24"><circle cx="16" cy="12" r="7"/></svg>')
    (output/'search').mkdir()
    event = dict(event='image_search_finished', candidate_evaluations=evaluations,
                 stop_reason='supported_models_exhausted', satisfactory=False)
    (output/'search'/'progress.jsonl').write_text('incomplete record\n'+json.dumps(event)+'\n')
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda *args: dict(passed=False,
        observed_foreground_pixels=10, output_foreground_pixels=9))
    gui.collect_result(folder, job, 0)
    assert job['quality'] == 'warning'
    assert job['search_summary']['candidate_evaluations'] == evaluations
    assert ('keine zusätzliche Modellsuche' in job['message']) == (evaluations == 0)
    assert ('123 Kandidaten' in job['message']) == (evaluations == 123)
    assert ('Modelle sind ausgeschöpft' in job['message']) == (evaluations == 123)


def test_cancel_stops_a_real_background_process(jobs, job):
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {"start_new_session": True}
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], **options)
    try:
        job.update(status="running", started=0)
        jobs.processes[job["id"]] = process
        cancelled = jobs.cancel(job["id"])
        assert cancelled["status"] == "cancelled"
        assert process.poll() is not None
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=10)


def test_routes_do_not_serve_arbitrary_files_or_cross_origin_requests(jobs, request, monkeypatch):
    stub_export_approval(monkeypatch)
    from http.client import HTTPConnection
    import threading

    server = gui.GuiServer(("127.0.0.1", 0), jobs)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def send(path, method="GET", headers="", data=b""):
        connection = HTTPConnection(*server.server_address, timeout=5)
        request_headers = dict(line.split(": ", 1) for line in headers.splitlines() if line)
        try:
            connection.request(method, path, body=data, headers=request_headers)
            response = connection.getresponse()
            return str(response.status).encode(), response.read()
        finally:
            connection.close()

    request.addfinalizer(server.server_close)
    request.addfinalizer(lambda: thread.join(timeout=5))
    request.addfinalizer(server.shutdown)

    assert b"200" in send("/")[0]
    assert b"404" in send("/../../README.md")[0]
    assert b"403" in send("/api/upload", "POST", "Origin: https://example.org\r\nX-ImageConverter: 1\r\n", image_bytes())[0]
    assert b"403" in send("/api/upload", "POST", "", image_bytes())[0]
    assert b'403' in send('/api/shutdown', 'POST', '', b'{}')[0]
    assert b'403' in send('/api/shutdown', 'POST', 'Origin: https://example.org\r\nX-ImageConverter: 1\r\n', b'{}')[0]
    assert b"400" in send("/api/jobs/" + "a" * 32 + "/start", "POST", "X-ImageConverter: 1\r\n", b"[]")[0]
    head, body = send("/api/upload?name=test.png", "POST", "X-ImageConverter: 1\r\n", image_bytes())
    assert b"201" in head
    uploaded = json.loads(body)
    assert b"200" in send("/api/jobs/" + uploaded["id"] + "/source")[0]
    assert b"404" in send("/api/jobs/" + uploaded["id"] + "/result")[0]
    export_path = '/api/jobs/' + uploaded['id'] + '/export'
    assert send(export_path)[0] == b'404'
    preview_path = '/api/jobs/' + uploaded['id'] + '/preview'
    assert send(preview_path)[0] == b'404'
    folder = jobs.folder(uploaded['id'])
    live_svg = b'<svg xmlns="http://www.w3.org/2000/svg"><rect width="10" height="10"/></svg>'
    (folder/'live-preview.svg').write_bytes(live_svg)
    assert send(preview_path) == (b'200', live_svg)
    assert send(export_path + '?download=1') == (b'200', live_svg)
    assert json.loads(send('/api/jobs/' + uploaded['id'])[1])['export_available']
    recovery_svg = live_svg.replace(b'10', b'12')
    (folder/'recovery.svg').write_bytes(recovery_svg)
    assert send(preview_path) == (b'200', live_svg)
    from src.imageConverterPreview import AttemptJournal
    journal = AttemptJournal(folder)
    journal.append(live_svg.decode(), 0)
    journal.append(recovery_svg.decode(), 255**2)
    attempts_path = '/api/jobs/' + uploaded['id'] + '/attempts'
    assert json.loads(send('/api/jobs/' + uploaded['id'])[1])['attempt_count'] == 2
    page = json.loads(send(attempts_path + '?after=1')[1])
    assert page['total'] == 2 and page['attempts'][0]['number'] == 2
    assert 'svg' not in page['attempts'][0]
    assert send(attempts_path + '?number=1') == (b'200', live_svg)
    assert send(attempts_path + '?number=2') == (b'200', recovery_svg)
    for query in ('?number=0', '?number=3', '?number=invalid', '?after=-1', '?after=invalid'):
        assert send(attempts_path + query)[0] == b'404'
    for path in ('/attempts', '/attempts.js', '/attempts.css'):
        assert send(path)[0] == b'200'
    assert 'native_file_dialogs' in json.loads(send('/api/config')[1])
    monkeypatch.setattr(gui, 'open_file_dialog', lambda *args: dict(selected=False))
    assert b'403' in send('/api/pick', 'POST', '', b'{"kind":"image"}')[0]
    assert b'400' in send('/api/pick', 'POST', 'X-ImageConverter: 1', b'[]')[0]
    assert json.loads(send('/api/pick', 'POST', 'X-ImageConverter: 1', b'{"kind":"image"}')[1]) == dict(selected=False)
    path = '/api/jobs/' + uploaded['id'] + '/workbench'
    assert b'409' in send(path, 'POST', 'X-ImageConverter: 1', b'{}')[0]
    finished_svg(jobs, jobs.jobs[uploaded['id']])
    code, data = send(path, 'POST', 'X-ImageConverter: 1', b'{}')
    assert code == b'201'
    assert json.loads(data)['source_job_id'] == uploaded['id']
