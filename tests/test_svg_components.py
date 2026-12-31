"""Reusable vectors must survive composition intact and still pass raster gates."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules import imageCompositeConverterSvgComponents as components
from src.imageConverterSample import render_svg


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setattr(components, 'ROOT', tmp_path)
    folder = tmp_path/'artifacts/converted_images/converted_svgs'
    folder.mkdir(parents=True)
    (folder/'tube.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="24" height="100" viewBox="0 0 24 100">
      <defs><linearGradient id="paint"><stop stop-color="#a0a800"/><stop offset="1" stop-color="#308060"/></linearGradient></defs>
      <rect width="24" height="100" fill="url(#paint)"/>
      <rect width="24" height="5" fill="#999999"/>
      <rect y="95" width="24" height="5" fill="#999999"/></svg>''')
    (folder/'motor.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="44" height="28" viewBox="0 0 44 28">
      <defs><linearGradient id="paint"><stop stop-color="#f2f2f2"/><stop offset="1" stop-color="#eeeeee"/></linearGradient></defs>
      <line x1="0" y1="14" x2="18" y2="14" stroke="#808080" stroke-width="2"/>
      <circle cx="30" cy="14" r="12" fill="url(#paint)" stroke="#808080" stroke-width="2"/>
      <text x="30" y="21" text-anchor="middle" fill="#666666" font-family="Arial" font-weight="bold" font-size="19">M</text></svg>''')
    return tmp_path


MANUAL = 'SVG-Bauteil: tube.svg bei 0 0 skaliert 1\nSVG-Bauteil: motor.svg bei 24 36 skaliert 1'


def test_manual_assembly_preserves_gradients_text_and_colliding_ids(library):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    svg, references, count = components.compose_components(MANUAL, np.full((100, 70, 3), 255, np.uint8))
    validate_svg_assertions(svg, description_assertions(MANUAL))
    drawing = ET.fromstring(svg)
    ids = [n.get('id') for n in drawing.iter() if n.get('id')]
    assert len(set(ids)) == len(ids) == 4
    assert {n.get('fill') for n in drawing.iter() if n.get('fill', '').startswith('url')} == {
        'url(#component0_paint)', 'url(#component1_paint)'}
    assert [n.text for n in drawing.iter() if n.tag.endswith('}text')] == ['M']
    assert len(references) == 2 and count >= 1


def test_automatic_placement_passes_independent_pixel_gates(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    # Independent flat scene: no composition helper or generated wrappers.
    expected = '''<svg xmlns="http://www.w3.org/2000/svg" width="70" height="100">
      <defs><linearGradient id="tube"><stop stop-color="#a0a800"/><stop offset="1" stop-color="#308060"/></linearGradient>
      <linearGradient id="motor"><stop stop-color="#f2f2f2"/><stop offset="1" stop-color="#eeeeee"/></linearGradient></defs>
      <rect width="24" height="100" fill="url(#tube)"/>
      <rect width="24" height="5" fill="#999999"/><rect y="95" width="24" height="5" fill="#999999"/>
      <line x1="24" y1="50" x2="42" y2="50" stroke="#808080" stroke-width="2"/>
      <circle cx="54" cy="50" r="12" fill="url(#motor)" stroke="#808080" stroke-width="2"/>
      <text x="54" y="57" text-anchor="middle" fill="#666666" font-family="Arial" font-weight="bold" font-size="19">M</text></svg>'''
    target = components.render_components(expected, 70, 100)
    svg, references, count = components.compose_components(
        'SVG-Bauteil: tube.svg\nSVG-Bauteil: motor.svg', target, seconds=5.)
    actual = render_svg(svg, 70, 100)
    quality = vector_candidate_quality(target, actual, svg)
    assert quality['passed'], (references, quality)
    assert references[0]['placement'] == [0, 0, 1.]
    assert np.allclose(references[1]['placement'], [24, 36, 1.], atol=.1), references
    assert count >= 2


@pytest.mark.parametrize('explicit', [False, True])
def test_ambiguous_equal_local_matches_are_compared_as_complete_assemblies(library, explicit):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration, configured_image_search
    folder = library/'artifacts/converted_images/converted_svgs'
    donor = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="20">'
             '<rect width="20" height="20" fill="#b02040"/></svg>')
    for name in ('a', 'b'):
        (folder/(name+'.svg')).write_text(donor, encoding='utf-8')
    target = render_svg('<svg xmlns="http://www.w3.org/2000/svg" width="70" height="30">'
        '<rect x="5" y="5" width="20" height="20" fill="#b02040"/>'
        '<rect x="45" y="5" width="20" height="20" fill="#b02040"/></svg>', 70, 30)
    description = 'SVG-Bauteil: a.svg\nSVG-Bauteil: b.svg'
    if explicit:
        description += ' bei 5 5 skaliert 1 vor a.svg'
    with search_configuration(mode='portfolio', adaptive=True, seed=2**64-1, budget=384, seconds=10, max_seconds=10):
        with configured_image_search('ambiguous_components') as session:
            svg, refs, _ = components.compose_components(description, target, seconds=10.)
    assert vector_candidate_quality(target, render_svg(svg, 70, 30), svg)['passed']
    assert {tuple(ref['placement']) for ref in refs} == {(5.,5.,1.),(45.,5.,1.)}
    if explicit:
        assert refs[1]['placement'] == [5.,5.,1.] and refs[1]['layer'] > refs[0]['layer']
    assert session.renderings <= 384 and not session.validated
    assert any(row['event'] == 'component_joint_localization' for row in session.attempts)


def test_automatic_placement_allows_empty_donor_margins_outside_canvas(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    folder = library/'artifacts/converted_images/converted_svgs'
    (folder/'padded.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg"
      width="45" height="40" viewBox="0 0 45 40">
      <rect x="20" y="12" width="12" height="16" fill="#6b8e23"
            stroke="#222222" stroke-width="2"/></svg>''')
    # Independently positioned paint fits, though the donor viewport cannot.
    expected = '''<svg xmlns="http://www.w3.org/2000/svg" width="26" height="30">
      <rect x="8" y="6" width="12" height="16" fill="#6b8e23"
            stroke="#222222" stroke-width="2"/></svg>'''
    target = components.render_components(expected, 26, 30)
    description = 'SVG-Bauteil: padded.svg'
    svg, references, _ = components.compose_components(description, target, seconds=5.)
    assert np.allclose(references[0]['placement'], [-12, -6, 1.]), references
    assert vector_candidate_quality(target, render_svg(svg, 26, 30), svg)['passed']
    components.validate_components(svg, description)
    manual = 'SVG-Bauteil: padded.svg bei -12 -6 skaliert 1'
    components.validate_components(svg, manual)
    # A stroke crossing the canvas is rejected even if most of the donor is empty.
    drawing = ET.fromstring(svg)
    drawing[0] = components.placed_component(components.load_component('padded.svg', 0), -20, -6, 1.)
    with pytest.raises(ValueError, match='Zeichenfläche'):
        components.validate_components(ET.tostring(drawing, encoding='unicode'), description)


def test_white_paint_is_part_of_component_bounds(library):
    folder = library/'artifacts/converted_images/converted_svgs'
    (folder/'white.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg"
      width="40" height="40" viewBox="0 0 40 40">
      <rect width="40" height="40" fill="white"/>
      <circle cx="20" cy="20" r="5" fill="black"/></svg>''')
    with pytest.raises(ValueError, match='Zeichenfläche'):
        components.compose_components('SVG-Bauteil: white.svg bei -10 -10 skaliert 1',
                                      np.full((20, 20, 3), 255, np.uint8))


@pytest.mark.parametrize('damage', ['missing', 'extra', 'paint', 'text', 'distort', 'move', 'root'])
def test_component_inventory_and_explicit_placement_cannot_be_bypassed(library, damage):
    svg, _, _ = components.compose_components(MANUAL, np.full((100, 70, 3), 255, np.uint8))
    root = ET.fromstring(svg)
    if damage == 'missing':
        root.remove(root[-1])
    elif damage == 'extra':
        ET.SubElement(root, '{'+components.NS+'}line', x1='0', x2='70')
    elif damage == 'paint':
        next(n for n in root.iter() if n.tag.endswith('}circle')).set('fill', 'white')
    elif damage == 'text':
        next(n for n in root.iter() if n.tag.endswith('}text')).text = ' M'
    elif damage == 'distort':
        root[-1].set('height', '20')
    elif damage == 'move':
        root[-1].set('x', '25')
    else:
        root.set('opacity', '0')
    with pytest.raises(ValueError):
        components.validate_components(ET.tostring(root, encoding='unicode'), MANUAL)


@pytest.mark.parametrize('text', ['SVG-Bauteil: ../tube.svg', 'SVG-Bauteil: https://host/tube.svg',
    'SVG-Bauteil: tube.svg bei 0 0 skaliert 0', 'SVG-Bauteil: tube.svg\nEin roter Kreis.'])
def test_invalid_directives_do_not_silently_drop_instructions(text):
    with pytest.raises(ValueError):
        components.parse_components(text)


def test_missing_source_and_active_svg_are_rejected(library):
    with pytest.raises(ValueError, match='gefunden'):
        components.load_component('unknown.svg', 0)
    (library/'artifacts/converted_images/converted_svgs/tube.svg').write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>')
    with pytest.raises(ValueError):
        components.load_component('tube.svg', 0)


def test_gui_collects_composition_and_rechecks_pixels(library):
    from src import imageConverterGui as gui
    from src.imageConverterComponents import convert
    from PIL import Image
    svg, _, _ = components.compose_components(MANUAL, np.full((100, 70, 3), 255, np.uint8))
    source = library/'source.png'
    Image.fromarray(render_svg(svg, 70, 100)).save(source)
    output = library/'output/refined.svg'
    convert(source, output, MANUAL, 2)
    job = dict(width=70, height=100, description=MANUAL)
    gui.collect_sample_result(library, job, 0)
    assert job['result'] and job['quality'] == 'passed', job
    # A changed raster invalidates a stale passing worker report.
    Image.new('RGB', (70, 100), '#ff0000').save(source)
    gui.collect_sample_result(library, job, 0)
    assert job['quality'] == 'warning'


def test_gui_starts_component_worker_with_current_svg_disabled(tmp_path, monkeypatch):
    import io
    from PIL import Image
    from src import imageConverterGui as gui
    description = ('SVG-Bauteil: AC0151_L.svg bei 0 0 skaliert 1\n'
                   'SVG-Bauteil: AC1000_L.svg bei 100 185 skaliert 1')
    svg, _, _ = components.compose_components(description, np.full((400, 190, 3), 255, np.uint8))
    stream = io.BytesIO()
    Image.fromarray(render_svg(svg, 190, 400)).save(stream, format='PNG')
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    manager = gui.Jobs(tmp_path/'jobs')
    manager.project_directory = tmp_path/'project'
    try:
        uploaded = manager.upload('assembled.png', stream.getvalue())
        started = manager.start(uploaded['id'], description, 'quick', use_current_svg=False)
        manager.threads[-1].join(timeout=30)
        result = manager.snapshot(started['id'])
        from tests.export_assertions import assert_measured_export
        assert_measured_export(result)
        assert result['sample_report']['stop_reason'] == 'svg_components_composed'
        assert result['project_save']['status'] == 'saved'
    finally:
        manager.close()


def test_real_motor_tube_conversion_passes_gui_worker_and_saved_svg_checks(tmp_path):
    from src import imageConverterGui as gui
    description = 'SVG-Bauteil: AC0151_L.svg\nSVG-Bauteil: AC1002_L.svg hinter AC0151_L.svg'
    donors = [components.load_component(spec['name'], i)[3]
              for i, spec in enumerate(components.parse_components(description))]
    before = [path.read_bytes() for path in donors]
    manager = gui.Jobs(tmp_path/'jobs')
    manager.project_directory = tmp_path/'project'
    try:
        uploaded = manager.upload('AC0152_L.jpg',
                                  (gui.ROOT/'artifacts/images_to_convert/AC0152_L.jpg').read_bytes())
        started = manager.start(uploaded['id'], description, 'quick', seed=42, use_current_svg=False)
        manager.threads[-1].join(timeout=60)
        result = manager.snapshot(started['id'])
        from tests.export_assertions import assert_measured_export
        assert_measured_export(result)
        assert result['pixel_quality']['within_canvas']
        assert result['pixel_quality']['overlap_passed']
        assert result['sample_report']['components'][1]['placement'][2] > 2
        assert result['sample_report']['components'][1]['layer'] == 0
        assert result['project_save']['status'] == 'saved'
        output = manager.folder(started['id'])/'result.svg'
        components.validate_components(output.read_text(encoding='utf-8'), description)
        assert gui.saved_svg_quality(manager.folder(started['id'])/'source.png', output)['passed']
        assert [path.read_bytes() for path in donors] == before
    finally:
        manager.close()


@pytest.mark.parametrize('description', [
    'SVG-Bauteil: a.svg hinter missing.svg',
    'SVG-Bauteil: a.svg hinter a.svg',
    'SVG-Bauteil: a.svg hinter b.svg\nSVG-Bauteil: b.svg hinter a.svg',
    'SVG-Bauteil: a.svg hinter b.svg\nSVG-Bauteil: b.svg\nSVG-Bauteil: b.svg',
])
def test_invalid_layer_references_are_rejected_before_start(description):
    with pytest.raises(ValueError, match='Ebenen'):
        components.parse_components(description)


def overlap_scene(library):
    # The misplaced foreground handle covers a small area of a large panel.
    # The independent raster instead shows the panel in front of the handle.
    folder = library/'artifacts/converted_images/converted_svgs'
    (folder/'panel.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">
      <rect width="100" height="100" fill="#408020"/></svg>''')
    (folder/'handle.svg').write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20">
      <line x1="0" y1="10" x2="40" y2="10" stroke="#777777" stroke-width="4"/></svg>''')
    expected = '''<svg xmlns="http://www.w3.org/2000/svg" width="140" height="100">
      <rect width="100" height="100" fill="#408020"/>
      <line x1="100" y1="50" x2="120" y2="50" stroke="#777777" stroke-width="4"/></svg>'''
    target = components.render_components(expected, 140, 100)
    description = ('SVG-Bauteil: panel.svg bei 0 0 skaliert 1\n'
                   'SVG-Bauteil: handle.svg bei 80 40 skaliert 1')
    return target, description


def test_small_handle_intrusion_fails_local_check_and_order_search_corrects_it(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality, vector_candidate_quality
    target, description = overlap_scene(library)
    drawing = ET.Element('{'+components.NS+'}svg', width='140', height='100',
                         viewBox='0 0 140 100', overflow='hidden')
    for i, spec in enumerate(components.parse_components(description)):
        drawing.append(components.placed_component(components.load_component(spec['name'], i), *spec['placement']))
    wrong = ET.tostring(drawing, encoding='unicode')
    pixels = render_svg(wrong, 140, 100)
    assert pixel_quality(target, pixels)['passed']  # Reproduces the global blind spot.
    quality = vector_candidate_quality(target, pixels, wrong)
    assert not quality['passed'] and not quality['overlap_passed']
    assert quality['overlap_regions'][0]['pixels'] == 80
    svg, references, _ = components.compose_components(description, target, seconds=5.)
    assert [ref['layer'] for ref in references] == [1, 0]
    assert vector_candidate_quality(target, render_svg(svg, 140, 100), svg)['passed']
    assert references[1]['placement'] == [80., 40., 1.]


@pytest.mark.parametrize('relation', ['hinter panel.svg', ''])
def test_layer_constraint_is_validated_against_actual_output(library, relation):
    target, description = overlap_scene(library)
    constrained = description+' '+relation if relation else description.replace(
        'panel.svg bei 0 0 skaliert 1', 'panel.svg bei 0 0 skaliert 1 vor handle.svg')
    svg, _, _ = components.compose_components(constrained, target, seconds=5.)
    drawing = ET.fromstring(svg)
    assert next(n.get('data-svg-component') for n in drawing[0].iter()
                if n.get('data-svg-component')) == 'handle.svg'
    drawing[:] = list(reversed(drawing))
    with pytest.raises(ValueError, match='Reihenfolge'):
        components.validate_components(ET.tostring(drawing, encoding='unicode'), constrained)


def test_explicit_wrong_layer_is_kept_and_result_remains_insufficient(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    target, description = overlap_scene(library)
    constrained = description+' vor panel.svg'
    svg, refs, _ = components.compose_components(constrained, target, seconds=5.)
    assert [ref['layer'] for ref in refs] == [0, 1]
    components.validate_components(svg, constrained)
    quality = vector_candidate_quality(target, render_svg(svg, 140, 100), svg)
    assert not quality['passed'] and not quality['overlap_passed']


def test_stale_worker_report_and_cached_gui_result_cannot_hide_intrusion(library, tmp_path):
    import io
    import json
    from PIL import Image
    from src import imageConverterGui as gui
    target, description = overlap_scene(library)
    description += ' vor panel.svg'
    svg, _, _ = components.compose_components(description, target, seconds=5.)
    manager = gui.Jobs(tmp_path/'jobs')
    stream = io.BytesIO()
    Image.fromarray(target).save(stream, format='PNG')
    job = manager.jobs[manager.upload('overlap.png', stream.getvalue())['id']]
    folder = manager.folder(job['id'])
    output = folder/'output'
    output.mkdir()
    (output/'refined.svg').write_text(svg, encoding='utf-8')
    (output/'refined.json').write_text(json.dumps(dict(
        passed=True, improved=False, stop_reason='svg_components_composed')), encoding='utf-8')
    job['description'] = description
    gui.collect_sample_result(folder, job, 0)
    assert job['quality'] == 'warning' and not job['pixel_quality']['overlap_passed']
    assert 'Überlappungsbereich' in job['message']
    job.update(quality='passed', pixel_quality={'passed': True},
               description_validation_version=gui.DESCRIPTION_VALIDATION_VERSION-1)
    manager.save(job)
    restored = gui.Jobs(manager.directory)
    try:
        result = restored.snapshot(job['id'])
        assert result['quality'] == 'warning' and not result['pixel_quality']['overlap_passed']
    finally:
        restored.close()
        manager.close()


@pytest.mark.parametrize('scale', [.6, 2.7])
def test_scaled_text_component_localization_keeps_original_svg_and_pixel_gates(library, scale):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    folder = library/'artifacts/converted_images/converted_svgs'
    donor = folder/'motor.svg'
    before = donor.read_bytes()
    source = f'''<svg xmlns="http://www.w3.org/2000/svg" width="160" height="120">
      <defs><linearGradient id="independent"><stop stop-color="#f2f2f2"/><stop offset="1" stop-color="#eeeeee"/></linearGradient></defs>
      <g transform="translate(10 20) scale({scale})">
        <line x1="0" y1="14" x2="18" y2="14" stroke="#808080" stroke-width="2"/>
        <circle cx="30" cy="14" r="12" fill="url(#independent)" stroke="#808080" stroke-width="2"/>
        <text x="30" y="21" text-anchor="middle" fill="#666666" font-family="Arial" font-weight="bold" font-size="19">M</text>
      </g></svg>'''
    target = components.render_components(source, 160, 120)
    svg, refs, _ = components.compose_components('SVG-Bauteil: motor.svg', target, seconds=10.)
    components.validate_components(svg, 'SVG-Bauteil: motor.svg')
    quality = vector_candidate_quality(target, components.render_components(svg, 160, 120), svg)
    assert quality['passed'], (refs, quality)
    assert donor.read_bytes() == before
    assert [n.text for n in ET.fromstring(svg).iter() if n.tag.endswith('}text')] == ['M']



def fitted_text_assembly(library):
    component=components.load_component('motor.svg',0)
    drawing=ET.Element('{'+components.NS+'}svg',width='70',height='80',viewBox='0 0 70 80',overflow='hidden')
    drawing.append(components.placed_component(component,10,20,1,text_adjustments={0:[1,-1,1,.85]}))
    return drawing


def test_native_component_text_fit_preserves_label_face_and_source_geometry(library):
    donor=library/'artifacts/converted_images/converted_svgs/motor.svg'
    before=donor.read_bytes()
    drawing=fitted_text_assembly(library)
    svg=ET.tostring(drawing,encoding='unicode')
    components.validate_components(svg,'SVG-Bauteil: motor.svg bei 10 20 skaliert 1')
    text=next(n for n in drawing.iter() if n.tag.endswith('}text'))
    assert text.text=='M' and text.get('font-family')=='Arial' and text.get('font-size')=='19'
    assert next(n for n in drawing.iter() if n.tag.endswith('}circle')).get('r')=='12'
    assert donor.read_bytes()==before


@pytest.mark.parametrize('damage',['label','face','body','clipped','nonfinite','unbounded'])
def test_component_text_fit_does_not_authorize_other_mutations(library,damage):
    drawing=fitted_text_assembly(library)
    text=next(n for n in drawing.iter() if n.tag.endswith('}text'))
    if damage=='label':text.text='W'
    elif damage=='face':text.set('font-family','Times New Roman')
    elif damage=='body':next(n for n in drawing.iter() if n.tag.endswith('}circle')).set('r','13')
    elif damage=='clipped':
        component=components.load_component('motor.svg',0)
        drawing[0]=components.placed_component(component,10,20,1,text_adjustments={0:[0,0,1,2]})
    elif damage=='nonfinite':text.set('data-svg-text-fit','nan 0 1 1')
    else:text.set('data-svg-text-fit','100 0 1 1')
    with pytest.raises(ValueError):
        components.validate_components(ET.tostring(drawing,encoding='unicode'),
            'SVG-Bauteil: motor.svg bei 10 20 skaliert 1')



def generated_canvas_component(library):
    donor=library/'artifacts/converted_images/converted_svgs/canvas.svg'
    donor.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="45" height="40" viewBox="0 0 45 40">'
        '<rect width="45" height="40" fill="#fdfdfd" data-role="background"/>'
        '<rect x="20" y="12" width="12" height="16" fill="#6b8e23" stroke="#222222" stroke-width="2"/></svg>')
    return donor


def test_generated_canvas_margin_preserves_original_paint_and_visible_pose(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    donor=generated_canvas_component(library);before=donor.read_bytes()
    target=components.render_components('<svg xmlns="http://www.w3.org/2000/svg" width="26" height="30">'
        '<rect width="26" height="30" fill="#fdfdfd"/>'
        '<rect x="8" y="6" width="12" height="16" fill="#6b8e23" stroke="#222222" stroke-width="2"/></svg>',26,30)
    description='SVG-Bauteil: canvas.svg bei -12 -6 skaliert 1'
    svg,refs,_=components.compose_components(description,target,seconds=5.)
    components.validate_components(svg,description)
    assert refs[0]['placement']==[-12.,-6.,1.]
    assert vector_candidate_quality(target,components.render_components(svg,26,30),svg)['passed']
    assert any(n.get('data-role')=='background' for n in ET.fromstring(svg).iter())
    assert donor.read_bytes()==before


@pytest.mark.parametrize('damage',['smaller','transformed'])
def test_component_viewport_crop_cannot_hide_a_changed_canvas(library,damage):
    generated_canvas_component(library)
    description='SVG-Bauteil: canvas.svg bei -12 -6 skaliert 1'
    svg,_,_=components.compose_components(description,np.full((30,26,3),253,np.uint8),seconds=2.)
    drawing=ET.fromstring(svg)
    identifier=drawing.get('clip-path')[5:-1]
    clip=next(n for n in drawing.iter() if n.get('id')==identifier)
    if damage=='smaller':clip[0].set('width','25')
    else:clip.set('transform','translate(1 0)')
    with pytest.raises(ValueError):
        components.validate_components(ET.tostring(drawing,encoding='unicode'),description)


def test_colored_canvas_backing_still_counts_as_physical_paint(library):
    donor=generated_canvas_component(library)
    donor.write_text(donor.read_text().replace('#fdfdfd','#204080'))
    with pytest.raises(ValueError,match='Zeichenfläche'):
        components.compose_components('SVG-Bauteil: canvas.svg bei -12 -6 skaliert 1',
                                      np.full((30,26,3),255,np.uint8),seconds=2.)


def test_component_letter_is_refitted_as_native_text_without_rewriting_donor(library):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    donor=library/'artifacts/converted_images/converted_svgs/motor.svg';before=donor.read_bytes()
    target=components.render_components('<svg xmlns="http://www.w3.org/2000/svg" width="70" height="60">'
        '<defs><linearGradient id="independent"><stop stop-color="#f2f2f2"/><stop offset="1" stop-color="#eeeeee"/></linearGradient></defs>'
        '<line x1="10" y1="30" x2="28" y2="30" stroke="#808080" stroke-width="2"/>'
        '<circle cx="40" cy="30" r="12" fill="url(#independent)" stroke="#808080" stroke-width="2"/>'
        '<text x="40" y="35" text-anchor="middle" fill="#666666" font-family="Arial" font-weight="bold" font-size="16">M</text></svg>',70,60)
    svg,refs,_=components.compose_components('SVG-Bauteil: motor.svg',target,seconds=10.)
    components.validate_components(svg,'SVG-Bauteil: motor.svg')
    assert vector_candidate_quality(target,components.render_components(svg,70,60),svg)['passed'],refs
    assert refs[0]['text_adjustments']
    assert [n.text for n in ET.fromstring(svg).iter() if n.tag.endswith('}text')]==['M']
    assert donor.read_bytes()==before
