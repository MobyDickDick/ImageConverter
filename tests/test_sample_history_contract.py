"""User-controlled starts, complete history, duplicates and original evidence."""
import io
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src import imageConverterGui as gui
from src.imageConverterSample import prepare_sample, render_svg, refine
from src.imageConverterSearchHistory import SearchHistory
from src.imageConverterPreview import AttemptJournal, PreviewPublisher

ROOT = Path(__file__).resolve().parents[1]
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
       '<circle cx="32" cy="32" r="20" fill="#bbb" stroke="#555" stroke-width="2"/></svg>')


@pytest.fixture
def manager(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    yield jobs
    jobs.close()


def upload(jobs,name='anonymous.png'):
    stream = io.BytesIO()
    Image.fromarray(render_svg(SVG,64,64)).save(stream,format='PNG')
    return jobs.jobs[jobs.upload(name,stream.getvalue())['id']]


def test_all_trials_including_poor_ones_influence_new_parameters():
    history = SearchHistory()
    for number in range(100):
        history.add(np.array([number/100, .5]), number/100)
    assert len(history) == 100
    before = history.proposal(np.random.default_rng(17))
    history.add(np.array([1.,1.]), 20.)
    after = history.proposal(np.random.default_rng(17))
    assert not np.array_equal(before,after)
    assert len(history.rows) == 101 and np.all(np.diff([0]+history.weights)>0)


def test_sharper_edges_cannot_compensate_for_worse_pixels_and_foreground():
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_improves,vector_quality_score
    baseline = dict(passed=False,normalized_mse=.00755,foreground_mse=.0166,
                    foreground_iou=.7678,edge_alignment=.7086)
    candidate = dict(passed=False,normalized_mse=.01305,foreground_mse=.0292,
                     foreground_iou=.7297,edge_alignment=.7700)
    assert vector_quality_score(candidate) < vector_quality_score(baseline)
    assert not vector_quality_improves(candidate,baseline)
    assert vector_quality_improves(dict(baseline,normalized_mse=.007),baseline)


def test_full_history_guides_fine_steps_without_jumping_out_of_the_trust_region():
    history = SearchHistory()
    history.add([.5,.5],.01)
    initial = history.proposal(np.random.default_rng(17),anchor=[.5,.5],radius=.01)
    history.add([1.,0.],.2)
    learned = history.proposal(np.random.default_rng(17),anchor=[.5,.5],radius=.01)
    assert not np.array_equal(initial,learned)
    assert np.max(abs(learned-.5)) <= .01+1e-12
    assert np.array_equal(history.best,[.5,.5])


def test_search_uses_complete_history_and_detects_old_vector_and_raster_duplicates(monkeypatch):
    from types import SimpleNamespace
    from src import imageConverterDraftSearch as search_module
    monkeypatch.setattr(search_module,'hypotheses',lambda *a:[])
    from src.iCCModules import imageCompositeConverterSceneProgram as compiler
    monkeypatch.setattr(compiler,'scene_program',lambda *a:None)
    # Generic native imports can create parameter histories even without the
    # bounded scene compiler. This witness deliberately exercises SVG-neighbor
    # duplicates; parameter import is covered by its own prepared tests.
    monkeypatch.setattr(compiler,'sample_parameters',lambda *a,**k:None)
    turns = [0]
    def repeat(svg,*a,**k):
        turns[0] += 1
        return SVG if turns[0]%2 else SVG.replace('<svg ',f'<svg data-attempt="{turns[0]}" ')
    monkeypatch.setattr(search_module,'native_neighbor',repeat)
    clock=lambda:2. if turns[0]>=4 else 0.
    monkeypatch.setattr(search_module,'time',SimpleNamespace(time=clock,monotonic=clock))
    historical = [dict(svg=SVG.replace('cx="32"',f'cx="{index+15}"'),mse=.1+index/100)
                  for index in range(30)]
    image = render_svg(SVG,64,64)[:,:,::-1].copy()
    report = search_module.search(image,'Ein Kreis.',seed=17,deadline=1.,
        initial_svg=prepare_sample(SVG.encode(),64,64),historical_observations=historical,
        consider=lambda *a:None,progress=lambda _:None)
    # One archived row is the incumbent itself; it must not get a second vote.
    assert report['historical_observations'] == 29
    assert report['duplicate_history_observations'] == 1
    assert report['history_observations'] >= 30
    assert report['duplicate_candidates'] > 0
    assert report['duplicate_rasters'] > 0
    assert turns[0]==4 and report['imported_native_models']==0


def test_newer_sample_file_is_reloaded_and_all_older_results_are_compared(manager,monkeypatch,tmp_path):
    monkeypatch.setattr(gui,'ROOT',tmp_path)
    samples = tmp_path/'artifacts/samples'
    samples.mkdir(parents=True)
    supplied = samples/'anonymous.svg'
    supplied.write_text(SVG.replace('cx="32"','cx="35"'))
    job = upload(manager)
    job['description'] = 'Ein Kreis.'
    project = manager.project_svg(job)
    project.parent.mkdir(parents=True)
    project.write_text(SVG.replace('r="20"','r="12"'))
    manager.use_best_svg(job)
    supplied.write_text(SVG)
    manager.use_best_svg(job)
    assert (manager.folder(job['id'])/'sample.svg').read_text() == SVG
    assert job['sample_origin'] == 'Vorhandenes SVG'
    assert job['starting_svg_count'] >= 2
    baseline = dict(passed=False,normalized_mse=.00755,foreground_mse=.0166,
                    foreground_iou=.7678,edge_alignment=.7086,
                    observed_foreground_pixels=200,output_foreground_pixels=200)
    tradeoff = dict(baseline,normalized_mse=.01305,foreground_mse=.0292,
                    foreground_iou=.7297,edge_alignment=.7700)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda source,path:tradeoff if path==project else baseline)
    manager.use_best_svg(job)
    assert job['sample_origin']=='Vorhandenes SVG'


def test_explicit_replacement_refreshes_revision_and_removal_stays_removed(manager):
    job = upload(manager)
    first = manager.attach_sample(job['id'],'same.svg',SVG.encode())
    second = manager.attach_sample(job['id'],'same.svg',SVG.replace('#bbb','#ccc').encode())
    assert first['sample_revision'] != second['sample_revision']
    manager.use_best_svg(job)
    assert '#ccc' in (manager.folder(job['id'])/'sample.svg').read_text()
    manager.attach_sample(job['id'],'',None)
    manager.use_best_svg(job)
    assert not job['sample'] and job['sample_disabled']


def test_a_deleted_attached_file_is_not_used_from_stored_flags(manager):
    job = upload(manager)
    manager.attach_sample(job['id'],'removed.svg',SVG.encode())
    (manager.folder(job['id'])/'sample.svg').unlink()
    manager.use_best_svg(job)
    assert not job['sample'] and not job['sample_pending']


def test_project_save_honors_supplied_reference_and_keeps_old_bytes_as_backup(manager,monkeypatch):
    job = upload(manager)
    manager.attach_sample(job['id'],'chosen.svg',SVG.encode())
    job.update(status='done',result=True,description='Ein Kreis.',quality='warning')
    result = manager.folder(job['id'])/'result.svg'
    result.write_text(SVG)
    project = manager.project_svg(job)
    project.parent.mkdir(parents=True)
    older = SVG.replace('stroke="#555"','stroke="#222"')
    project.write_text(older)
    baseline = dict(passed=False,normalized_mse=.00755,foreground_mse=.0166,
                    foreground_iou=.7678,edge_alignment=.7086,
                    observed_foreground_pixels=200,output_foreground_pixels=200)
    tradeoff = dict(baseline,normalized_mse=.01305,foreground_mse=.0292,
                    foreground_iou=.7297,edge_alignment=.7700)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda source,path:tradeoff if path==project else baseline)
    manager.publish_best(job['id'])
    assert job['project_save']['status']=='saved'
    assert project.read_text()==SVG
    backups = list((manager.project_directory/'gui_history').glob('*/*.svg'))
    assert len(backups)==1 and backups[0].read_text()==older


@pytest.mark.parametrize('reuse',[False,True])
def test_all_attempts_are_transferred_even_from_an_unsuccessful_renamed_job(manager,reuse):
    old = upload(manager,'old.png')
    journal = AttemptJournal(manager.folder(old['id']))
    for offset in range(30):
        journal.append(SVG.replace('cx="32"',f'cx="{offset+15}"'),float(offset+1))
    old['status'] = 'error'
    other = upload(manager,'renamed.png')
    manager.use_best_svg(other,select=reuse)
    from src.imageConverterHistoryIndex import HistoryIndex
    with HistoryIndex(manager.directory/'search-history.sqlite') as history:
        rows = list(history.observations(other['source_sha256']))
    assert not (manager.folder(other['id'])/'search-starts/history.jsonl').exists()
    assert len(rows) == 30
    assert rows[0]['svg'] == journal.read(1)['svg']
    assert rows[-1]['svg'] == journal.read(30)['svg']


def test_duplicate_observations_are_identified_across_restarts_and_svg_encodings(tmp_path):
    target = render_svg(SVG,64,64)
    Image.fromarray(target).save(tmp_path/'source.png')
    for svg in (SVG,SVG.replace('<circle ','<circle id="different-encoding" ')):
        publisher = PreviewPublisher(tmp_path/'source.png',tmp_path/'live-preview.svg',description='Ein Kreis.')
        publisher.consider(svg,target,bgr=False)
        publisher.close()
    journal = AttemptJournal(tmp_path)
    assert not journal.read(1)['duplicate']
    assert journal.read(2)['duplicate']
    assert journal.read(2)['duplicate_of']['number'] == 1
    assert journal.read(2)['attempt_number'] == 1
    assert not journal.read(2)['new_attempt'] and journal.page()['unique_total'] == 1
    assert journal.read(1)['raster_sha256'] == journal.read(2)['raster_sha256']


def test_editor_gradient_measurement_matches_the_standards_renderer():
    from tools.evaluate_svg_text_baseline import render_librsvg
    svg = prepare_sample((ROOT/'artifacts/samples/AC0204_S.svg').read_bytes(),25,20)
    primary = render_svg(svg,25,20)[:,:,::-1].copy()
    reference = render_librsvg(svg,25,20)
    assert np.mean(np.square(primary.astype(float)-reference))/255**2 < .0001


def test_simplified_model_cannot_replace_the_better_actual_template(tmp_path,monkeypatch):
    from src.iCCModules import imageCompositeConverterSceneProgram as compiler
    from src.iCCModules import imageCompositeConverterPrimitiveEvolution as evolution
    wrong = SVG.replace('cx="32"','cx="18"')
    target = render_svg(SVG,64,64)
    Image.fromarray(target).save(tmp_path/'source.png')
    (tmp_path/'sample.svg').write_text(SVG)
    program = compiler.scene_program('Ein Kreis.')
    from src import imageConverterDraftSearch as draft
    def propose_worse(*args, **kwargs):
        kwargs['consider'](wrong,{})
        return dict(stop_reason='prepared_worse_model')
    monkeypatch.setattr(draft,'search',propose_worse)
    refine(tmp_path/'source.png',tmp_path/'sample.svg',tmp_path/'result.svg','Ein Kreis.',.5,seed=17)
    assert np.array_equal(render_svg((tmp_path/'result.svg').read_text(),64,64),target)


def test_template_alignment_reserves_time_for_native_shape_refinement(tmp_path,monkeypatch):
    from src import imageConverterDraftSearch as draft
    from src.iCCModules import imageCompositeConverterSampleAlignment as alignment
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime

    original = SVG.replace('cx="32"', 'cx="25"')
    target = render_svg(SVG,64,64)
    Image.fromarray(target).save(tmp_path/'source.png')
    (tmp_path/'sample.svg').write_text(original)
    deadlines = {}

    def align(root, image, renderer, **kwargs):
        deadlines['alignment'] = kwargs['deadline']
        svg = ET.tostring(root,encoding='unicode')
        return dict(svg=svg,rendered=kwargs['initial'],error=.1,
                    evaluations=0,accepted=0,transform=None)

    def search(image, description, **kwargs):
        deadlines['search'] = time.monotonic()+kwargs['deadline']-time.time()
        assert np.array_equal(image,target[:,:,::-1])
        assert 'cx="25"' in kwargs['initial_svg']
        kwargs['consider'](SVG,{})
        return dict(stop_reason='prepared_native_refinement')

    monkeypatch.setattr(alignment,'align_sample',align)
    monkeypatch.setattr(adaptive,'preferred_quality',lambda _:False)
    # Exercise the fallback: a successful native model intentionally retains
    # its bounded construction instead of entering unconstrained continuation.
    monkeypatch.setattr(runtime,'scene_reconstruction_fitters',lambda:())
    monkeypatch.setattr(draft,'search',search)
    report = refine(tmp_path/'source.png',tmp_path/'sample.svg',tmp_path/'result.svg',
                    'Ein Kreis.',10,seed=17)
    assert deadlines['alignment'] < deadlines['search']
    assert report['continuation']['stop_reason']=='prepared_native_refinement'
    assert report['improved']
    assert np.array_equal(render_svg((tmp_path/'result.svg').read_text(),64,64),target)


@pytest.mark.parametrize('case',[
    'worse_pixels','worse_independent','better_preview','foreign_start','disabled_start','strict_mode',
])
def test_start_with_unmet_relation_remains_an_image_floor_without_a_false_pass(tmp_path,monkeypatch,case):
    # Exercise final adoption with supplied measurements; no renderer or worker.
    reference=SVG.replace('<svg ','<svg data-test-variant="reference" ',1)
    candidate=SVG.replace('cx="32"','cx="20"').replace('<svg ','<svg data-test-variant="candidate" ',1)
    improved=SVG.replace('cx="32"','cx="31"').replace('<svg ','<svg data-test-variant="improved" ',1)
    (tmp_path/'sample.svg').write_text(reference,encoding='utf-8')
    (tmp_path/'result.svg').write_text(candidate,encoding='utf-8')
    Image.new('RGB',(64,64),'white').save(tmp_path/'source.png')
    if case=='better_preview':
        (tmp_path/'live-preview.svg').write_text(improved,encoding='utf-8')

    def quality(text,independent=False):
        loss = .1 if 'data-test-variant="reference"' in text else .02 if 'data-test-variant="improved"' in text else .4
        if case=='worse_independent' and 'data-test-variant="candidate"' in text:
            loss = .3 if independent else .05
        return dict(passed=False,normalized_mse=loss,foreground_mse=loss,
                    foreground_iou=1-loss,edge_alignment=1-loss,
                    observed_foreground_pixels=10,output_foreground_pixels=10)

    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    normalized=[]
    monkeypatch.setattr(gui,'contain_result',lambda path,*args:normalized.append(path))
    monkeypatch.setattr(gui,'saved_svg_quality',lambda source,path:quality(path.read_text(encoding='utf-8')))
    monkeypatch.setattr(gui,'result_description_error',lambda path,text:
                        'primitive_relation:broken_horizontal_symmetry' if 'data-test-variant="reference"' in path.read_text(encoding='utf-8') else '')
    monkeypatch.setattr(gui,'result_inventory_error',lambda path,text,**kwargs:
                        'foreign_object' if case=='foreign_start' and path.name=='sample.svg' else '')
    import src.imageConverterPreview as preview
    monkeypatch.setattr(preview,'standards_quality',lambda pixels,svg:quality(svg,independent=True))
    job=dict(width=64,height=64,description='Ein Kreis.',result=True,quality='warning',
             profile='explore5',sample=True,use_current_svg=True,sample_disabled=case=='disabled_start',
             conversion_policy='description_only_v1' if case=='strict_mode' else 'description_guided_v1')
    gui.retain_best_preview(tmp_path,job)
    final=(tmp_path/'result.svg').read_text(encoding='utf-8')
    assert (tmp_path/'sample.svg').read_text(encoding='utf-8')==reference
    assert tmp_path/'sample.svg' not in normalized
    assert job['quality']=='warning'
    if case in {'worse_pixels','worse_independent','foreign_start','strict_mode'}:
        assert final==reference and job['retained_start']
        assert job['description_error']=='primitive_relation:broken_horizontal_symmetry'
        assert not job['geometric_draft'] and not job['general_search_reference_passed']
    elif case=='better_preview':
        assert 'data-test-variant="improved"' in final and not job['description_error']
    else:
        assert final==candidate and not job.get('retained_start')


@pytest.mark.parametrize('profile',['quick','explore5'])
@pytest.mark.per_test_timeout(45,fail_on_timeout=True)
def test_reported_original_preserves_the_supplied_solution_in_real_gui_worker(manager,monkeypatch,tmp_path,profile):
    from tools.evaluate_svg_text_baseline import render_librsvg
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    name = 'AC0204_S.jpg'
    sample = ROOT/'artifacts/samples/AC0204_S.svg'
    original = sample.read_bytes()
    source = ROOT/'artifacts/images_to_convert'/name
    description = next(node.get('beschreibung') for node in ET.parse(
        ROOT/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild') if node.text==name)
    monkeypatch.setitem(gui.PROFILES,profile,(3,10))
    uploaded = manager.upload(name,source.read_bytes())
    manager.attach_sample(uploaded['id'],sample.name,original)
    started = manager.start(uploaded['id'],description,profile,seed=17)
    manager.threads[-1].join(35)
    result = manager.snapshot(started['id'])
    (tmp_path/'result-report.json').write_text(json.dumps(result,indent=2))
    assert result['status']=='done' and result['result'],result
    folder = manager.folder(started['id'])
    baseline = gui.saved_svg_quality(folder/'source.png',folder/'sample.svg')
    final = gui.saved_svg_quality(folder/'source.png',folder/'result.svg')
    comparison=dict(baseline=baseline,final=final,
                    baseline_description_error=gui.result_description_error(folder/'sample.svg',description),
                    final_description_error=gui.result_description_error(folder/'result.svg',description))
    (tmp_path/'comparison-report.json').write_text(json.dumps(comparison,indent=2))
    assert (not final['passed'],gui.vector_comparison_score(final)) <= (not baseline['passed'],gui.vector_comparison_score(baseline)+1e-10),comparison
    assert sample.read_bytes()==original
    with Image.open(folder/'source.png') as opened:
        pixels = np.asarray(opened.convert('RGB'))[:,:,::-1].copy()
    h,w = pixels.shape[:2]
    svg = (folder/'result.svg').read_text(encoding='utf-8')
    independent = render_librsvg(svg,w,h)
    independent_quality = pixel_quality(pixels,independent)
    baseline_independent = pixel_quality(pixels,render_librsvg(prepare_sample(original,w,h),w,h))
    comparison = np.concatenate([pixels,render_librsvg(prepare_sample(original,w,h),w,h),independent],axis=1)
    Image.fromarray(comparison[:,:,::-1]).resize((w*18,h*6)).save(tmp_path/'original-template-result.png')
    (tmp_path/'independent.json').write_text(json.dumps(dict(result=independent_quality,template=baseline_independent),indent=2))
    assert independent_quality['normalized_mse'] <= baseline_independent['normalized_mse'] + .0001


def test_user_approved_template_is_durable_source_bound_and_revocable(manager, monkeypatch):
    job = upload(manager)
    attached = manager.attach_sample(job['id'], 'handmade.svg', SVG.encode())
    job = manager.jobs[attached['id']]
    approved = manager.approve(job['id'], 'sample')
    assert approved['manual_approval']['verdict']=='user_approved'
    path = manager.approved_svg(job)
    assert path and path.is_file()
    content = path.read_bytes()
    other = upload(manager, 'renamed.png')
    assert manager.approved_svg(other)==path
    # A description conflict must not silently discard the user's visual floor.
    monkeypatch.setattr(gui, 'saved_svg_quality', lambda *a: dict(passed=False,
        observed_foreground_pixels=10, output_foreground_pixels=10,
        normalized_mse=.01, foreground_mse=.02, foreground_iou=.8, edge_alignment=.8))
    monkeypatch.setattr(gui, 'result_description_error', lambda *a: 'primitive_relation:broken_horizontal_symmetry')
    manager.use_best_svg(other)
    assert other['sample_origin']=='Manuell als gelungen bestätigt'
    assert (manager.folder(other['id'])/'sample.svg').read_bytes()==content
    Image.new('RGB',(64,64),'red').save(manager.folder(other['id'])/'source.png')
    assert manager.approved_svg(other) is None
    manager.approve(job['id'], 'remove')
    assert manager.approved_svg(job) is None
    assert path.read_bytes()==content


def test_user_approval_rejects_active_job_and_detects_modified_archive(manager):
    job = upload(manager)
    manager.attach_sample(job['id'], 'handmade.svg', SVG.encode())
    job['status']='running'
    with pytest.raises(gui.RequestError):
        manager.approve(job['id'], 'sample')
    job['status']='ready'
    manager.approve(job['id'], 'sample')
    path = manager.approved_svg(job)
    path.write_text(SVG.replace('#bbb','#aaa'))
    assert manager.approved_svg(job) is None


def test_existing_template_reaches_measurement_before_relation_repair(monkeypatch):
    from src import imageConverterDraftSearch as draft
    from src.iCCModules.imageCompositeConverterSearchPortfolio import standalone_image_search
    target = render_svg(SVG,64,64)[:,:,::-1].copy()
    observed = []
    original = draft.validate_proposal_geometry
    def reject_start(svg, assertions, **kwargs):
        # An unmet relation does not make the template's inventory foreign.
        # Structural admission must still see the original valid circle.
        if 'r="20"' in svg and not kwargs.get('compiled_only', False):
            raise ValueError('relation_needs_repair')
        return original(svg,assertions,**kwargs)
    monkeypatch.setattr(draft,'validate_proposal_geometry',reject_start)
    with standalone_image_search('prepared-template-regression',seconds=3,seed=17):
        report = draft.search(target,'Ein Kreis.',deadline=time.time()+2,seed=17,
            initial_svg=SVG,consider=lambda svg,q:observed.append(svg),progress=lambda _:None)
    assert observed and 'r="20"' in observed[0]
    assert report['imported_native_models']>=1
    assert report['starting_models']>=1
    assert report['optimization_improvements']>=1
    assert report['template_free_probability']==.2
    assert report['template_local_proposals']>0


@pytest.mark.parametrize('independent_better',[False,True])
def test_served_preview_protects_template_across_worker_handoffs(manager,monkeypatch,independent_better):
    job = upload(manager)
    manager.attach_sample(job['id'],'manual.svg',SVG.encode())
    folder = manager.folder(job['id'])
    candidate = folder/'live-preview.svg'
    candidate.write_text(SVG.replace('cx="32"','cx="10"'))
    baseline = dict(passed=False,normalized_mse=.1,foreground_mse=.2,
                    foreground_iou=.6,edge_alignment=.6)
    better = dict(passed=False,normalized_mse=.05,foreground_mse=.1,
                  foreground_iou=.8,edge_alignment=.8)
    monkeypatch.setattr(gui,'saved_svg_quality',lambda source,path: baseline if path.name=='sample.svg' else better)
    monkeypatch.setattr(gui,'result_inventory_error',lambda *a:'')
    import src.imageConverterPreview as preview
    monkeypatch.setattr(preview,'standards_quality',lambda target,svg:
        better if independent_better and 'cx="10"' in svg else baseline)
    from src import imageConverterTemplateGuard as guard
    monkeypatch.setattr(guard, '_measure', lambda target, svg:
        (.05, .05 if independent_better else .2) if 'cx="10"' in svg
        else (.4, .4) if 'cx="5"' in svg else (.1, .1))
    expected = candidate if independent_better else folder/'sample.svg'
    assert manager.preview_file(job['id'])==expected
    # Cached decisions are keyed by bytes, not a worker's path or reported score.
    candidate.write_text(SVG.replace('cx="32"','cx="5"'))
    assert manager.preview_file(job['id'])==folder/'sample.svg'
    job['use_current_svg']=False
    # Disabling automatic reuse does not disable an explicitly attached SVG.
    assert manager.preview_file(job['id'])==folder/'sample.svg'
    job['sample_disabled']=True
    assert manager.preview_file(job['id']).read_bytes()==(folder/'sample.svg').read_bytes()


@pytest.mark.parametrize('full_background',[True,False])
def test_template_model_import_uses_viewbox_background_not_root_pixel_size(full_background):
    from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters
    from src.imageConverterDraftSearch import declared_program
    width = 200 if full_background else 160
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="25" height="20" viewBox="0 0 200 150">'
           f'<rect width="{width}" height="150" fill="#eeeeee"/>'
           '<circle cx="70" cy="75" r="40" fill="white" stroke="gray"/></svg>')
    values = sample_parameters(declared_program('Ein Kreis.'),svg,25,20,project=True)
    if full_background:
        assert values is not None
        assert np.allclose(values.reshape(-1,17)[0,:4],[.35,.5,.4,.5])
    else:
        assert values is None  # A smaller painted rectangle is a real extra object.
