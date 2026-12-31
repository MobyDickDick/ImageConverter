"""Persist improvements, reuse the current SVG, and allow an explicit fresh search."""
import io
from pathlib import Path

from PIL import Image
import pytest

from src import imageConverterGui as gui
from src.imageConverterSample import render_svg

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><rect x="5" y="4" width="12" height="16" fill="#225599"/></svg>'


@pytest.fixture
def manager(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    yield jobs
    jobs.close()


def upload(jobs,name='picture.png'):
    data = io.BytesIO()
    Image.fromarray(render_svg(SVG,32,24)).save(data,format='PNG')
    result = jobs.upload(name,data.getvalue())
    return jobs.jobs[result['id']]


@pytest.mark.parametrize('legacy_origin_only', [False, True])
def test_resized_explicit_template_survives_reselection_and_retry(manager, monkeypatch, legacy_origin_only):
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterCanvas import _dimensions, _mapping

    data = io.BytesIO()
    Image.new('RGB', (30, 60), 'white').save(data, format='PNG')
    uploaded = manager.upload('AC0531_2_M.jpg', data.getvalue())
    job = manager.jobs[uploaded['id']]
    # Use a different local coordinate system, as in an editor-authored L SVG.
    large = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80" '
             'viewBox="0 0 20 40"><rect id="selected-panel" x="1" y="1" '
             'width="18" height="38" fill="green"/></svg>')
    manager.attach_sample(job['id'], 'AC0531_2_L.svg', large.encode())
    sample = manager.folder(job['id'])/'sample.svg'
    selected = sample.read_bytes()
    root = ET.fromstring(selected)
    assert (root.get('width'), root.get('height')) == ('30', '60')
    _, _, view = _dimensions(root, 30, 60)
    assert _mapping(root, 30, 60, view) == (1.5, 1.5, 0., 0.)
    assert root.find('.//{*}rect').get('id') == 'selected-panel'

    project = manager.project_svg(job)
    project.parent.mkdir(parents=True, exist_ok=True)
    project.write_text(SVG, encoding='utf-8')
    baseline = dict(passed=False, normalized_mse=.1, foreground_mse=.1,
                    foreground_iou=.5, edge_alignment=.5,
                    observed_foreground_pixels=100, output_foreground_pixels=100)
    better = dict(baseline, passed=True, normalized_mse=0., foreground_mse=0.,
                  foreground_iou=1., edge_alignment=1.)
    monkeypatch.setattr(gui, 'saved_svg_quality',
                        lambda source, path: better if path == project else baseline)
    monkeypatch.setattr(gui, 'result_description_error', lambda *args: '')
    manager.use_best_svg(job)
    assert not job['sample_pending']
    if legacy_origin_only:
        job.pop('sample_explicit')
    manager.use_best_svg(job)
    assert sample.read_bytes() == selected
    assert job['sample_origin'] == 'Geladene Vorlage'
    assert job['sample_name'] == 'AC0531_2_L.svg'

    job['status'] = 'done'
    retry = manager.editable(job['id'])
    manager.use_best_svg(retry)
    assert (manager.folder(retry['id'])/'sample.svg').read_bytes() == selected
    assert gui.explicit_sample_selected(retry)


@pytest.mark.parametrize('legacy_origin_only', [False, True])
def test_reloaded_explicit_template_wins_over_saved_and_approved_candidates(
        manager, monkeypatch, legacy_origin_only):
    import json

    monkeypatch.setattr(gui.Jobs, '_check_description', lambda *args: None)
    data = io.BytesIO()
    Image.new('RGB', (32, 24), 'white').save(data, format='PNG')
    uploaded = manager.upload('selected.png', data.getvalue())
    attached = manager.attach_sample(uploaded['id'], 'chosen.svg',
                                    SVG.replace('#225599', 'green').encode())
    job = manager.jobs[attached['id']]
    sample = manager.folder(job['id'])/'sample.svg'
    chosen = sample.read_bytes()
    job.update(sample_pending=False, status='done', description='Ein Rechteck.')
    if legacy_origin_only:
        job.pop('sample_explicit')
    manager.save(job)

    project = manager.project_svg(job)
    project.parent.mkdir(parents=True, exist_ok=True)
    project.write_text(SVG, encoding='utf-8')
    approved = manager.project_directory/'approved.svg'
    approved.write_text(SVG.replace('#225599', 'red'), encoding='utf-8')
    baseline = dict(passed=False, normalized_mse=.1, foreground_mse=.1,
                    foreground_iou=.5, edge_alignment=.5,
                    observed_foreground_pixels=100, output_foreground_pixels=100)
    better = dict(baseline, passed=True, normalized_mse=0., foreground_mse=0.,
                  foreground_iou=1., edge_alignment=1.)
    monkeypatch.setattr(gui, 'saved_svg_quality',
                        lambda source, path: better if path in (project, approved) else baseline)
    monkeypatch.setattr(gui, 'result_description_error', lambda *args: '')
    restored = gui.Jobs(manager.directory)
    restored.project_directory = manager.project_directory
    monkeypatch.setattr(restored, 'approved_svg', lambda _: approved)
    try:
        recovered = restored.jobs[job['id']]
        assert gui.explicit_sample_selected(recovered)
        restored.use_best_svg(recovered)
        assert sample.read_bytes() == chosen
        assert recovered['sample_name'] == 'chosen.svg'
        assert recovered['sample_origin'] == 'Geladene Vorlage'
        starts = json.loads((sample.parent/'search-starts/manifest.json').read_text(encoding='utf-8'))
        assert {'Manuell als gelungen bestätigt', 'Gespeichertes Projekt-SVG'} <= {
            item['origin'] for item in starts['candidates']}
    finally:
        restored.close()


@pytest.mark.parametrize('stem,expected', [
    ('AC0304_M_sia', ['AC0304_M_sia', 'AC0304_L_sia', 'AC0304_S_sia']),
    ('AC0304_1M_sia', ['AC0304_1M_sia', 'AC0304_1L_sia', 'AC0304_1S_sia']),
    ('AC0561_sia_M', ['AC0561_sia_M', 'AC0561_sia_L', 'AC0561_sia_S']),
    ('picture', ['picture']),
])
def test_sample_size_candidates_keep_numbered_and_standard_variants(tmp_path, stem, expected):
    assert gui.sample_size_candidates(tmp_path, stem) == [tmp_path/(name+'.svg') for name in expected]


def test_larger_size_sample_enters_gui_start_selection(manager, monkeypatch, tmp_path):
    monkeypatch.setattr(gui, 'ROOT', tmp_path)
    job = upload(manager, 'AC0304_M_sia.jpg')
    sample = tmp_path/'artifacts/samples/AC0304_L_sia.svg'
    sample.parent.mkdir(parents=True, exist_ok=True)
    # Same drawing in a larger coordinate system: preparation must retain
    # the viewBox and let the renderer map it onto the smaller source.
    larger = SVG.replace('width="32" height="24"',
                         'width="64" height="48" viewBox="0 0 32 24"')
    sample.write_text(larger, encoding='utf-8')
    manager.use_best_svg(job)
    assert job['sample']
    assert job['sample_name'] == sample.name
    assert job['sample_origin'] == 'Vorhandenes SVG'
    assert job['starting_svg_quality']['passed']
    assert (manager.folder(job['id'])/'sample.svg').read_text(encoding='utf-8') == larger


def test_better_history_is_used_even_when_a_current_project_svg_exists(manager):
    old = upload(manager)
    (manager.folder(old['id'])/'result.svg').write_text(SVG,encoding='utf-8')
    old.update(result=True,status='done',quality='passed')
    job = upload(manager)
    target = manager.project_svg(job)
    target.parent.mkdir(parents=True)
    current = SVG.replace('#225599','#255599')
    target.write_text(current,encoding='utf-8')
    manager.use_best_svg(job)
    assert (manager.folder(job['id'])/'sample.svg').read_text(encoding='utf-8') == SVG
    assert job['sample_origin']=='Bisheriges Ergebnis'
    assert job['starting_svg_count'] == 2


def test_previous_result_is_reused_by_image_content_after_renaming(manager):
    old = upload(manager)
    (manager.folder(old['id'])/'result.svg').write_text(SVG,encoding='utf-8')
    old.update(result=True,status='done')
    job = upload(manager,'renamed.png')
    manager.use_best_svg(job)
    assert job['sample'] and job['sample_origin']=='Bisheriges Ergebnis'
    assert (manager.folder(job['id'])/'sample.svg').read_text(encoding='utf-8')==SVG


@pytest.mark.parametrize('completed,legacy',[(False,False),(True,False),(True,True)])
def test_explicit_template_is_used_despite_disabled_automatic_reuse(manager,monkeypatch,completed,legacy):
    job = upload(manager)
    attached = manager.attach_sample(job['id'],'manual.svg',SVG.encode())
    assert attached['sample_explicit']
    if legacy:
        job.pop('sample_explicit')
    if completed:
        job['status']='done'
    calls = []
    def run(identifier):
        running = manager.jobs[identifier]
        calls.append((running.get('use_current_svg'),running.get('sample_pending')))
        running['status']='done'
    monkeypatch.setattr(manager,'run',run)
    started=manager.start(attached['id'],'Ein blaues Rechteck.','quick',use_current_svg=False)
    manager.threads[-1].join(5)
    assert calls==[(True,True)]
    assert manager.jobs[started['id']]['use_current_svg'] is True
    assert gui.explicit_sample_selected(manager.jobs[started['id']])


@pytest.mark.parametrize('description,module',[
    ('Ein blaues Rechteck.','src.imageConverterSample'),
    ('Ein Rechteck. Unten am Rechteck befindet sich eine vertikale Linie.','src.imageConverterSample'),
])
def test_worker_receives_explicit_sample_and_search_start_manifest(manager,monkeypatch,description,module):
    import json
    job=upload(manager)
    manager.attach_sample(job['id'],'manual.svg',SVG.encode())
    prepared=(manager.folder(job['id'])/'sample.svg').read_text(encoding='utf-8')
    job.update(status='running',started=gui.time.time(),profile='quick',search_seed=0,
               use_current_svg=False,description=description)
    calls=[]
    def capture(command,**kwargs):
        calls.append((command,kwargs['env']))
        raise OSError('Captured selected sample command')
    monkeypatch.setattr(gui.subprocess,'Popen',capture)
    manager.run(job['id'])
    assert len(calls)==1 and module in calls[0][0]
    assert calls[0][1]['ICC_GUI_USE_STARTS']=='1'
    if module=='src.imageConverterSample':
        command=calls[0][0]
        assert float(command[command.index('--seconds')+1]) > gui.PROFILES['quick'][1]*.75
        assert Path(command[command.index('--sample')+1]).read_text(encoding='utf-8')==prepared
    folder=manager.folder(job['id'])
    manifest=json.loads((folder/'search-starts/manifest.json').read_text(encoding='utf-8'))
    assert any((folder/'search-starts'/candidate['file']).read_text(encoding='utf-8')==prepared
               for candidate in manifest['candidates'])
    assert 'Captured selected sample command' in job['message']


def test_removing_explicit_template_allows_a_fresh_start(manager,monkeypatch):
    job=upload(manager)
    manager.attach_sample(job['id'],'manual.svg',SVG.encode())
    removed=manager.attach_sample(job['id'],'',None)
    assert not removed['sample_explicit'] and not removed['sample']
    monkeypatch.setattr(manager,'run',lambda identifier:None)
    started=manager.start(job['id'],'Ein Rechteck.','quick',use_current_svg=False)
    manager.threads[-1].join(5)
    assert started['use_current_svg'] is False
    assert not gui.explicit_sample_selected(manager.jobs[started['id']])


def test_disabled_checkbox_runs_regular_converter_and_still_saves_improvement(manager,monkeypatch):
    job = upload(manager)
    automatic=manager.project_svg(job)
    automatic.parent.mkdir(parents=True)
    automatic.write_text(SVG.replace('#225599','#447799'),encoding='utf-8')
    manager.use_best_svg(job)
    manager.use_best_svg(job)
    assert job['sample'] and not gui.explicit_sample_selected(job)
    job.update(status='running',started=gui.time.time(),profile='quick',search_seed=0,
               use_current_svg=False,description='Ein blaues Rechteck.')
    calls = []
    class Process:
        returncode = 0
        def __init__(self,command,**kwargs):
            calls.append(command)
            path = manager.folder(job['id'])/'output/converted_svgs/UPLOAD.svg'
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(SVG,encoding='utf-8')
        def wait(self,timeout):
            pass
        def poll(self):
            return 0
    monkeypatch.setattr(gui.subprocess,'Popen',Process)
    manager.run(job['id'])
    assert len(calls)==2 and 'src.imageCompositeConverter' in calls[0]
    assert 'src.imageConverterDraft' in calls[1]
    assert 'src.imageConverterSample' not in calls[0]
    assert job['project_save']['status']=='saved'
    assert (render_svg(manager.project_svg(job).read_text(encoding='utf-8'),32,24)==render_svg(SVG,32,24)).all()


@pytest.mark.parametrize('previous',['faded.svg','without_template.svg'])
@pytest.mark.per_test_timeout(75, fail_on_timeout=True)
def test_real_sample_run_follows_raster_and_next_attempt_reuses_saved_svg(manager,previous):
    fixture = Path(__file__).parent/'fixtures/sample_contrast'
    job = manager.upload('contrast.png',(fixture/'source.png').read_bytes())
    attached = manager.attach_sample(job['id'],'manual.svg',(fixture/'sample.svg').read_bytes())
    description = (fixture/'description.txt').read_text(encoding='utf-8')
    target = manager.project_svg(manager.jobs[attached['id']])
    target.parent.mkdir(parents=True)
    target.write_bytes((fixture/previous).read_bytes())
    before_quality = gui.saved_svg_quality(manager.folder(attached['id'])/'source.png', target)
    before_error = gui.result_description_error(target, description)
    started = manager.start(attached['id'],description,'quick')
    manager.threads[-1].join(60)
    result = manager.snapshot(started['id'])
    from tests.export_assertions import assert_measured_export
    assert_measured_export(result)
    assert result['project_save']['status'] in {'unchanged', 'saved'}
    after_quality = gui.saved_svg_quality(manager.folder(result['id'])/'source.png',target)
    assert after_quality['passed'] and not gui.result_description_error(target, description)
    assert (False, False, gui.vector_comparison_score(after_quality)) <= (
        bool(before_error), not before_quality['passed'], gui.vector_comparison_score(before_quality))
    backups = list((manager.project_directory/'gui_history').glob('*/*.svg'))
    if result['project_save']['status'] == 'unchanged':
        assert not backups
    else:
        assert len(backups)==1 and backups[0].read_bytes()==(fixture/previous).read_bytes()
    saved = target.read_bytes()
    # A new process and retry must discover the current file, not restart from
    # the old pale result or the originally attached unaligned assembly.
    restored = gui.Jobs(manager.directory)
    restored.project_directory = manager.project_directory
    try:
        # An editable retry deliberately retains the user's explicit template.
        # Exercise automatic reuse with a fresh upload of the same source;
        # explicit-template persistence has its own regression above.
        uploaded = restored.upload('contrast.png', (fixture/'source.png').read_bytes())
        retry = restored.jobs[uploaded['id']]
        retry['description']=description
        assert not gui.explicit_sample_selected(retry)
        restored.use_best_svg(retry)
        chosen = restored.folder(retry['id'])/'sample.svg'
        if chosen.read_bytes() == saved:
            assert retry['sample_origin']=='Gespeichertes Projekt-SVG'
        else:
            # A strictly better historical observation may dominate the
            # current file. Rechecking starts must preserve that improvement.
            from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_improves
            assert not gui.result_description_error(chosen, description)
            assert vector_quality_improves(gui.saved_svg_quality(restored.folder(retry['id'])/'source.png',chosen),after_quality)
    finally:
        restored.close()


def test_smaller_global_error_cannot_replace_svg_with_better_contours(manager):
    fixture = Path(__file__).parent/'fixtures/sample_contrast'
    uploaded = manager.upload('contrast.png',(fixture/'source.png').read_bytes())
    job = manager.jobs[uploaded['id']]
    job.update(status='done',result=True,quality='passed',use_current_svg=False,
               description=(fixture/'description.txt').read_text(encoding='utf-8'))
    target = manager.project_svg(job)
    target.parent.mkdir(parents=True)
    target.write_bytes((fixture/'faded.svg').read_bytes())
    (manager.folder(job['id'])/'result.svg').write_bytes((fixture/'without_template.svg').read_bytes())
    manager.publish_best(job['id'])
    assert job['project_save']['status'] in {'unchanged', 'skipped'}
    assert target.read_bytes()==(fixture/'faded.svg').read_bytes()


@pytest.mark.parametrize('value',['false',0,None])
def test_reuse_option_rejects_ambiguous_non_boolean_values(manager,value):
    job = upload(manager)
    with pytest.raises(gui.RequestError,match='Wahrheitswert'):
        manager.start(job['id'],'Ein Rechteck.','quick',use_current_svg=value)
