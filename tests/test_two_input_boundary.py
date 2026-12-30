"""The automatic path must not consume saved, target-specific solutions."""
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import pytest
from PIL import Image

from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio


def test_strict_configuration_drops_target_memory_and_restores_parent(tmp_path):
    with portfolio.search_configuration(mode='portfolio', directory=tmp_path,
            allow_memory=True, compatibility_drafts=True, primitive_memory=tmp_path/'population',
            form_memory=tmp_path/'forms.sqlite'):
        parent = portfolio.settings()
        parent['images']['old-image'] = object()
        with portfolio.two_input_configuration():
            strict = portfolio.settings()
            assert strict['two_input_only'] and not strict['allow_memory']
            assert not strict['compatibility_drafts'] and not strict['images']
            assert strict['primitive_memory'] is strict['form_memory'] is None
            assert strict['form_history'] == 'fixed'
        assert portfolio.settings() is parent and parent['allow_memory']
        assert parent['primitive_memory'] == tmp_path/'population'


def test_public_conversion_defaults_to_strict_even_inside_assisted_context(monkeypatch):
    from src import imageCompositeConverter as app
    monkeypatch.setattr(app, '_syncRemainingRuntimeBindings', lambda: {})
    monkeypatch.setattr(app, '_restoreRemainingRuntimeBindings', lambda _: None)
    calls = []
    def convert(*args):
        calls.append((args[-1], portfolio.settings()['two_input_only']))
        return 'output'
    monkeypatch.setattr(app.imageCompositeConverterRemaining_helpers, 'convertRange', convert)
    with portfolio.search_configuration(allow_memory=True):
        assert app.convertRange('images', 'descriptions.csv', 1) == 'output'
        assert portfolio.settings()['allow_memory']
    assert calls == [(True, True)]


def test_regression_data_is_requested_only_for_explicit_regression_arguments(monkeypatch):
    from src import imageCompositeConverter as app
    calls = []
    def load():
        calls.append('requested')
        monkeypatch.setattr(app, 'AC08_REGRESSION_SET_NAME', 'requested-set')
        monkeypatch.setattr(app, 'AC08_REGRESSION_VARIANTS', ('AC0811_L',))
    monkeypatch.setattr(app, '_load_legacy_catalog_metadata', load)
    assert app.parseArgs(['images']).execution_mode == 'semantic-only'
    assert not calls
    args = app.parseArgs(['images', '--ac08-regression-set', '--ac08-regression-variant', 'AC0811_L'])
    assert calls == ['requested'] and args.ac08_regression_variant == ['AC0811_L']


@pytest.mark.parametrize('name', ['AC0811_L', 'unseen-picture'])
def test_catalog_parameters_and_sample_lookup_are_not_consulted(monkeypatch, name):
    from src.iCCModules import imageCompositeConverterSemanticParams as params
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    def forbidden(*args, **kwargs):
        pytest.fail('Catalog geometry or saved sample was consulted')
    monkeypatch.setattr(runtime.os.path, 'isdir', forbidden)
    with portfolio.two_input_configuration():
        assert params.makeBadgeParamsImpl(32, 32, name, None,
            get_base_name_fn=forbidden, build_ar0100_badge_params_fn=forbidden,
            build_ac0223_badge_params_fn=forbidden, make_ac08_badge_params_fn=forbidden) is None
        assert runtime._try_load_sample_svg(img_path=name+'.png', base_name=name) is None


def test_strict_population_does_not_open_memory_lock_or_folder(monkeypatch, tmp_path):
    from src.iCCModules import imageCompositeConverterPrimitiveEvolution as evolution
    def forbidden(*args, **kwargs):
        pytest.fail('Persistent population accessed')
    monkeypatch.setattr(evolution, 'memory_lock', forbidden)
    monkeypatch.setattr(evolution, 'memory_folder', forbidden)
    from src.iCCModules import imageCompositeConverterSceneProgram as scene_program
    monkeypatch.setattr(scene_program, 'sample_parameters', forbidden)
    prior = tmp_path/'search-starts/history.jsonl'
    prior.parent.mkdir()
    prior.write_text(json.dumps({'svg': 'old-solution', 'mse': 0.})+'\n', encoding='utf-8')
    monkeypatch.setenv('ICC_GUI_PREVIEW_OUTPUT', str(tmp_path/'preview.svg'))
    @evolution.locked_memory
    def consume(image, description, render_fn, **options):
        return options['resume']
    with portfolio.search_configuration(mode='portfolio', directory=tmp_path, two_input_only=True):
        assert consume(np.zeros((8, 8, 3), dtype=np.uint8), 'Ein Kreis.', None,
                       directory=tmp_path/'old-solution', resume=True) is False
        image = np.full((8, 8, 3), 255, dtype=np.uint8)
        evolution.evolve_primitives(image, 'Ein Rechteck.', lambda svg,w,h: image.copy(),
                                    directory=tmp_path/'old-solution', seconds=1., max_evaluations=1)
    assert not (tmp_path/'old-solution').exists()


def test_reflection_never_uses_catalog_family_recipes_in_automatic_mode(monkeypatch):
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    from src.iCCModules import imageCompositeConverterSemantic as semantic
    monkeypatch.setattr(semantic, 'load_semantic_badge_families',
                        lambda: pytest.fail('Catalog family metadata read'))
    description = 'Grauer Kreis mit grauem Rand und hellgrauem Hintergrund'
    results = []
    with portfolio.two_input_configuration():
        for name in ('AC0811_L', 'unseen_picture'):
            _, params = Reflection({name: description}).parseDescription(name, name+'.png')
            results.append((params['mode'], params['label'], params['geometry_ir'], params['effective_description']))
    assert results[0] == results[1]


def test_strict_handoff_retains_counters_but_discards_cached_rasters(tmp_path):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy
    source = tmp_path/'anonymous.png'
    source.write_bytes(b'input-bytes')
    session = ImageSearch(SearchPolicy(seconds=10., max_seconds=20.), seed=17, render_budget=32)
    state = session.handoff(deadline=time.monotonic()+20.)
    state.update(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                 candidates=[['poisoned', 'old-candidate']], rasters=[['poisoned', 'not-a-raster']])
    handoff = tmp_path/'context.json'
    handoff.write_text(json.dumps(state), encoding='utf-8')
    with portfolio.search_configuration(mode='portfolio', seed=17, budget=32,
                                        handoff=handoff, two_input_only=True):
        with portfolio.configured_image_search(str(source)) as current:
            assert not current.candidates and not current.render_memo


@pytest.mark.parametrize('explicit', [False, True])
def test_gui_cold_default_and_explicit_template_have_different_input_modes(tmp_path, monkeypatch, explicit):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    manager = gui.Jobs(tmp_path/'jobs')
    manager.project_directory = tmp_path/'project'
    monkeypatch.setattr(manager, '_check_description', lambda _: None)
    monkeypatch.setattr(manager, '_persist_description', lambda _: None)
    monkeypatch.setattr(manager, 'snapshot', lambda identifier: dict(manager.jobs[identifier]))
    monkeypatch.setattr(manager, 'run', lambda _: None)
    data = io.BytesIO()
    Image.new('RGB', (32, 24), 'white').save(data, format='PNG')
    try:
        job = manager.upload('AC0811_L.png', data.getvalue())
        if explicit:
            manager.attach_sample(job['id'], 'manual.svg',
                b'<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24"><rect width="32" height="24" fill="white"/></svg>')
        started = manager.start(job['id'], 'Ein Rechteck.', 'quick', seed=17)
        manager.threads[-1].join(5)
        assert started['conversion_inputs'] == ('explicit_template' if explicit else 'image_description')
        assert started['use_current_svg'] is explicit
        assert bool(started.get('sample')) is explicit
    finally:
        manager.close()


def test_strict_preview_ignores_foreign_history_and_saved_output(tmp_path, monkeypatch):
    from src.imageConverterPreview import PreviewPublisher
    source = tmp_path/'source.png'
    Image.new('RGB', (8, 8), 'white').save(source)
    output = tmp_path/'preview.svg'
    output.write_text('invalid old SVG', encoding='utf-8')
    old = tmp_path/'old.sqlite'
    old.write_bytes(b'not a valid database')
    monkeypatch.setenv('ICC_GUI_HISTORY_DATABASE', str(old))
    with portfolio.two_input_configuration():
        preview = PreviewPublisher(source, output, description='Ein Rechteck.')
        try:
            assert str(preview.history.path) == ':memory:'
            assert preview.best_error == float('inf')
        finally:
            preview.close()
    assert old.read_bytes() == b'not a valid database'
    assert output.read_text(encoding='utf-8') == 'invalid old SVG'


def test_real_cli_is_filename_invariant_with_poisoned_saved_solutions(tmp_path):
    from tools.run_plan_b_variations import render
    import cv2
    source_svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20">'
        '<rect width="20" height="20" fill="#fefefe"/>'
        '<circle cx="10" cy="10" r="8.9" stroke-width="1.2" fill="#f2f2f2" stroke="#949494"/></svg>')
    source = render(source_svg, 20, 20)
    outputs = []
    for name in ('AC0811_L', 'unseen_picture'):
        inputs = tmp_path/name
        inputs.mkdir()
        assert cv2.imwrite(str(inputs/(name+'.png')), source)
        descriptions = inputs/'descriptions.csv'
        with descriptions.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Wurzelform', 'Beschreibung'])
            writer.writerow([name, 'Grauer Kreis mit grauem Rand und hellgrauem Hintergrund'])
        samples = inputs/'samples'
        samples.mkdir()
        (samples/(name+'.svg')).write_text('not a usable SVG', encoding='utf-8')
        output = inputs/'output'
        memory = output/'search'
        memory.mkdir(parents=True)
        (memory/'form-history.sqlite3').write_bytes(b'poisoned persisted solution')
        command = [sys.executable, '-m', 'src.imageCompositeConverter', str(inputs),
            '--descriptions-path', str(descriptions), '--output-dir', str(output),
            '--start', name, '--end', name, '--search-seed', '17', '--search-budget', '96',
            '--search-policy', 'fixed', '--search-min-seconds', '0', '--iterations', '1',
            '--fail-on-batch-failures', '--log-file', str(inputs/'cli.log')]
        if name == 'AC0811_L':
            command.append('--no-isolate-conversion')
        completed = subprocess.run(command, cwd=Path(__file__).resolve().parents[1],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        assert completed.returncode == 0, completed.stdout.decode('utf-8', errors='replace')[-6000:]
        result = output/'converted_svgs'/(name+'.svg')
        assert result.is_file(), completed.stdout.decode('utf-8', errors='replace')[-6000:]
        outputs.append(result.read_text(encoding='utf-8'))
        runs = list((output/'reports/runs').glob('*/run.json'))
        assert len(runs) == 1
        contract = json.loads(runs[0].read_text(encoding='utf-8'))['input_contract']
        assert contract == dict(mode='image_description', prior_solutions_allowed=False, legacy_quality_passes=0)
        assert (memory/'form-history.sqlite3').read_bytes() == b'poisoned persisted solution'
    assert outputs[0] == outputs[1]
