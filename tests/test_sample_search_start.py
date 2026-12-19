"""Prepared quantity, projected-start and displayed-baseline regressions."""
import io

import numpy as np
import pytest
from PIL import Image

from src.imageConverterDraftSearch import declared_program
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters,program_svg


@pytest.mark.parametrize('tspan', [False, True])
def test_labelled_template_import_repairs_connector_and_keeps_text_size_searchable(tspan):
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
    from src.imageConverterParameterSpace import active_fields
    description = 'Kreisrunde Kelle mit Griff nach rechts. Im Kreis ist "rH" geschrieben.'
    program = declared_program(description)
    label = '<tspan x="25" y="34.2">rH</tspan>' if tspan else 'rH'
    svg = ('<svg width="80" height="60" viewBox="0 0 80 60">'
           '<circle cx="25" cy="30" r="20" fill="#eee" stroke="#777"/>'
           '<line x1="44.9" y1="30.1" x2="75" y2="30.3" stroke="#777"/>'
           '<text x="25" y="34.2" font-size="12px" font-family="Arial" '
           'font-weight="bold" text-anchor="middle" fill="#555">'+label+'</text></svg>')
    values = sample_parameters(program, svg, 80, 60, project=True)
    assert values is not None
    values = values.reshape(-1, STRIDE)
    index = next(i for i,obj in enumerate(program['objects']) if obj['kind']=='text')
    assert values[index,3] == pytest.approx(12/60)
    assert 3 in active_fields(program, True)[index]
    for size in (10., 12., 14.):
        proposal = values.copy()
        proposal[index,3] = size/60
        candidate = program_svg(program, proposal, 80, 60)
        validate_known_geometry(candidate, description_assertions(description))
        validate_svg_assertions(candidate, description_assertions(description))


@pytest.mark.parametrize('text', [
    '<text x="25" y="34" font-size="12">XX</text>',
    '<text x="25" y="34" font-size="12"><tspan dy="4">rH</tspan></text>',
    '<text x="25" y="34" font-size="12" transform="rotate(15)">rH</text>',
])
def test_label_projection_declines_foreign_or_unsupported_text_runs(text):
    description = 'Kreisrunde Kelle mit Griff nach rechts. Im Kreis ist "rH" geschrieben.'
    svg = ('<svg width="80" height="60"><circle cx="25" cy="30" r="20"/>'
           '<line x1="45" y1="30" x2="75" y2="30"/>'+text+'</svg>')
    assert sample_parameters(declared_program(description), svg, 80, 60, project=True) is None


def test_ac0849_l_template_can_enter_relation_preserving_search():
    from pathlib import Path
    from xml.etree import ElementTree as ET
    from src.imageConverterSample import prepare_sample
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
    root = Path(__file__).resolve().parents[1]
    description = next(node.get('beschreibung') for node in ET.parse(
        root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
        if node.text == 'AC0849_L.jpg')
    program = declared_program(description)
    svg = prepare_sample((root/'artifacts/samples/AC0849_L.svg').read_bytes(), 45, 25)
    values = sample_parameters(program, svg, 45, 25, project=True)
    assert values is not None
    candidate = program_svg(program, values, 45, 25)
    validate_known_geometry(candidate, description_assertions(description))
    # Admission to relation-preserving search checks the compiled geometry.
    # The catalogue also claims whole-scene symmetry, including an asymmetric
    # label. That unresolved claim must still prevent final certification.
    with pytest.raises(ValueError, match='uncompiled_relations:symmetry'):
        validate_svg_assertions(candidate, description_assertions(description))


def test_global_symmetry_of_labelled_kelle_is_not_silently_certified():
    description = ('Kreisrunde Kelle mit Griff nach rechts. Im Kreis ist "rH" geschrieben. '
                   'Die Form ist spiegelsymmetrisch bezüglich einer horizontalen Symmetrieachse.')
    svg = ('<svg width="80" height="60"><circle cx="25" cy="30" r="20"/>'
           '<line x1="45" y1="30" x2="75" y2="30"/>'
           '<text x="25" y="34.2" text-anchor="middle" font-size="12">rH</text></svg>')
    with pytest.raises(ValueError, match='uncompiled_relations:symmetry'):
        validate_svg_assertions(svg, description_assertions(description))


@pytest.mark.parametrize('noun,kind',[('Quadrat','square'),('Rechteck','rect'),('Raute','rhombus')])
@pytest.mark.parametrize('adjective',['','dunkelgrauen ','gestrichelten '])
def test_unquantified_qualified_parent_diagonals_mean_both_corners(noun,kind,adjective):
    assertions=description_assertions(f'Ein {noun} mit {adjective}Diagonalen.')
    assert assertions['objects']=={kind:1,'diagonal':2}
    assert sum(r['kind']=='diagonal' for r in assertions['description_scene']['relations'])==2


@pytest.mark.parametrize('wording,count',[
    ('einer dunkelgrauen Diagonalen',1),('einer Diagonale',1),
    ('zwei dunkelgrauen Diagonalen',2),('drei dunkelgrauen Diagonalen',3),
])
def test_explicit_counts_are_not_replaced_by_plural_inference(wording,count):
    assert description_assertions('Ein Quadrat mit '+wording+'.')['objects']['diagonal']==count


@pytest.mark.parametrize('text',[
    'Ein Quadrat ohne dunkelgraue Diagonalen.',
    'Ein Quadrat ohne Diagonalen.',
])
def test_negated_diagonals_are_not_added(text):
    assert not description_assertions(text)['objects'].get('diagonal')


GRADIENT=('<defs><linearGradient id="paint" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="60" y2="60">'
          '<stop offset="0" stop-color="#bbb7b7"/><stop offset="1" stop-color="#d8d9d6"/>'
          '</linearGradient><linearGradient id="linked" href="#paint" gradientTransform="rotate(20)"/></defs>')


def test_projection_imports_geometry_with_viewbox_and_linked_user_space_paint():
    program=declared_program('Ein Quadrat.')
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80" viewBox="10 20 50 40">'
         +GRADIENT+'<rect x="20" y="30" width="20" height="20" fill="url(#linked)" stroke="#888" stroke-width="1"/></svg>')
    assert sample_parameters(program,svg,100,80) is None
    values=sample_parameters(program,svg,100,80,project=True)
    assert values is not None
    row=values.reshape(1,STRIDE)[0]
    np.testing.assert_allclose(row[:4],[.4,.5,.4,.5])
    assert row[5]==pytest.approx(2/8)
    np.testing.assert_allclose(row[6:9],np.mean([[187,183,183],[216,217,214]],axis=0)/255)
    validate_svg_assertions(program_svg(program,values,100,80),description_assertions('Ein Quadrat.'))


DESCRIPTION=('Links: zwei Dreiecke, deren Spitzen sich berühren. '
             'Rechts: Quadrat mit dunkelgrauen Diagonalen. Eine horizontale Linie. '
             'Die Form ist symmetrisch bezüglich einer horizontalen Symmetrieachse.')
SOURCE=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="80">'+GRADIENT+
        '<polygon points="20,30 8,10 32,10" fill="url(#linked)" stroke="#888"/>'
        '<polygon points="20,30 32,50.3 8,50.3" fill="url(#linked)" stroke="#888"/>'
        '<rect x="55" y="20" width="20" height="20" fill="#eee" stroke="#888"/>'
        '<line x1="55" y1="20" x2="75" y2="40" stroke="#888"/>'
        '<line x1="55" y1="40" x2="75" y2="20" stroke="#888"/>'
        '<line x1="20" y1="30" x2="55" y2="30" stroke="#888"/></svg>')


def test_nearly_symmetric_start_can_be_projected_without_certifying_original_geometry():
    original=SOURCE
    with pytest.raises(ValueError):
        validate_svg_assertions(original,description_assertions(DESCRIPTION))
    program=declared_program(DESCRIPTION)
    values=sample_parameters(program,original,100,80,project=True)
    assert values is not None
    projected=program_svg(program,values,100,80)
    validate_svg_assertions(projected,description_assertions(DESCRIPTION))
    assert SOURCE==original


def test_projected_sample_produces_actual_general_search_renderings():
    import time
    from src.imageConverterSample import render_svg
    from src.imageConverterDraftSearch import search
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration,configured_image_search
    image=render_svg(SOURCE,100,80)[:,:,::-1].copy()
    observations=[]
    with search_configuration(mode='portfolio',adaptive=True,seed=23,budget=48,seconds=15,max_seconds=15):
        with configured_image_search('independent-projected-start') as session:
            session.bind_reference(image)
            report=search(image,DESCRIPTION,deadline=time.time()+15,seed=23,initial_svgs=[SOURCE],
                consider=lambda svg,quality:observations.append(svg),progress=lambda _:None)
            assert session.renderings>1
    assert report['imported_native_models']>0,report
    assert report['distinct_geometries']>1,report
    assert observations


@pytest.mark.parametrize('status',['running','error'])
@pytest.mark.parametrize('candidate',['worse','better','equal','broken'])
def test_display_and_export_preserve_explicit_baseline_until_a_suitable_improvement(tmp_path,monkeypatch,status,candidate):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    manager=gui.Jobs(tmp_path/'jobs')
    try:
        data=io.BytesIO(); Image.new('RGB',(32,24),'white').save(data,format='PNG')
        uploaded=manager.upload('independent.png',data.getvalue())
        job=manager.jobs[uploaded['id']]
        reference='<svg width="32" height="24"><rect width="10" height="10" fill="gray"/></svg>'
        manager.attach_sample(job['id'],'chosen.svg',reference.encode())
        job.update(status=status,description='Ein Rechteck.',use_current_svg=True,result=False,started=gui.time.time())
        folder=manager.folder(job['id'])
        original=(folder/'sample.svg').read_bytes()
        (folder/'manual-preview.svg').write_text(reference.replace('<svg ',f'<svg data-test-variant="{candidate}" ',1),encoding='utf-8')
        monkeypatch.setattr(gui,'result_inventory_error',lambda *a,**k:'')
        monkeypatch.setattr(gui,'result_known_geometry_error',lambda path,*a:'broken' if candidate=='broken' and path.name!='sample.svg' else '')
        def quality(source,path):
            loss=.1 if path.name=='sample.svg' or candidate=='equal' else .05 if candidate in {'better','broken'} else .4
            return dict(normalized_mse=loss,foreground_mse=loss,foreground_iou=1-loss,edge_alignment=1-loss,passed=False)
        monkeypatch.setattr(gui,'saved_svg_quality',quality)
        from src import imageConverterPreview as preview
        def independent(target,svg):
            loss=.05 if candidate in {'better','broken'} and 'data-test-variant' in svg else .4 if candidate=='worse' and 'data-test-variant' in svg else .1
            return dict(normalized_mse=loss,foreground_mse=loss,foreground_iou=1-loss,edge_alignment=1-loss,passed=False)
        monkeypatch.setattr(preview,'standards_quality',independent)
        # Equal metrics on byte-different files do not establish a strict
        # improvement. Both renderers must agree before replacing the start.
        expected='manual-preview.svg' if candidate=='better' else 'sample.svg'
        assert manager.export_file(job['id']).name==expected
        assert (folder/'sample.svg').read_bytes()==original
    finally:
        if 'job' in locals():
            job['status']='error'
        manager.close()


def test_pre_alignment_keeps_rigidly_rotated_native_geometry():
    from src.imageConverterSample import repair_sample_contract
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
    description = 'Eine vertikale Linie.'
    svg = ('<svg width="40" height="40"><g transform="rotate(37 20 20)">'
           '<line x1="20" y1="5" x2="20" y2="35" stroke="black"/></g></svg>')
    assert repair_sample_contract(svg,description,40,40)==svg
    with pytest.raises(ValueError):
        validate_svg_assertions(svg,description_assertions(description))
    extra = svg.replace('</svg>','<line x1="5" y1="5" x2="5" y2="35" stroke="black"/></svg>')
    with pytest.raises(ValueError,match='logical_object_count'):
        repair_sample_contract(extra,description,40,40)
