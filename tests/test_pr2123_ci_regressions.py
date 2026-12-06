"""Prepared witnesses for the completed PR 2123 CI failures; no catalogue patches."""
import copy
import math

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, sample_parameters
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry, validate_scene_relations
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
from src.iCCModules import imageCompositeConverterChevronPanel as chevron
from src.iCCModules import imageCompositeConverterRegionalFit as regional
from src.iCCModules import imageCompositeConverterDescriptionRegistration as registration
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.imageConverterDraftSearch import FONTS, font_neighbor, transfer_object_proposal, hypotheses


def gradient_sample(definitions, fill='inherited'):
    return ('<svg xmlns="http://www.w3.org/2000/svg" '
            'xmlns:xlink="http://www.w3.org/1999/xlink" width="100" height="100">'
            f'<defs>{definitions}</defs><rect x="10" y="20" width="60" height="40" '
            f'fill="url(#{fill})" stroke="#777777"/></svg>')


def rectangle_program():
    return dict(objects=[dict(id='rect_0',kind='rect')],relations=[],paint_claims=[])


@pytest.mark.parametrize('href',['href','xlink:href'])
def test_inherited_gradient_stops_import_without_an_empty_list_crash(href):
    definitions = ('<linearGradient id="base" x1="0" y1="0" x2="0" y2="1">'
                   '<stop offset="0" stop-color="#102030"/>'
                   '<stop offset="1" stop-color="#a0b0c0"/></linearGradient>'
                   f'<linearGradient id="middle" {href}="#base"/>'
                   f'<linearGradient id="inherited" {href}="#middle"/>')
    imported = sample_parameters(rectangle_program(),gradient_sample(definitions),100,100)
    assert imported is not None
    row = imported.reshape(-1,STRIDE)[0]
    np.testing.assert_allclose(row[6:9],np.array([16,32,48])/255)
    np.testing.assert_allclose(row[12:15],np.array([160,176,192])/255)
    assert row[15]==1. and row[16]==pytest.approx(.25)


@pytest.mark.parametrize('definitions',[
    '<linearGradient id="inherited"/>',
    '<linearGradient id="inherited" href="#missing"/>',
    '<linearGradient id="inherited" href="#other"/><linearGradient id="other" href="#inherited"/>',
    '<linearGradient id="inherited"><stop offset="0" stop-color="red"/></linearGradient>',
    '<linearGradient id="inherited" gradientUnits="userSpaceOnUse">'
    '<stop offset="0" stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient>',
    '<linearGradient id="inherited"><stop offset="0" stop-color="red" stop-opacity=".5"/>'
    '<stop offset="1" stop-color="blue"/></linearGradient>',
    '<linearGradient id="inherited"><stop offset=".2" stop-color="red"/>'
    '<stop offset=".8" stop-color="blue"/></linearGradient>',
    '<linearGradient id="inherited" x2="nan"><stop offset="0" stop-color="red"/>'
    '<stop offset="1" stop-color="blue"/></linearGradient>',
])
def test_unrepresentable_sample_gradients_decline_without_crashing(definitions):
    assert sample_parameters(rectangle_program(),gradient_sample(definitions),100,100) is None


def test_malformed_sample_xml_declines_without_crashing():
    assert sample_parameters(rectangle_program(),'<svg>',100,100) is None


def test_strokeless_sample_does_not_gain_a_black_outline():
    svg = '<svg width="100" height="100"><rect x="10" y="20" width="60" height="40" fill="#abcdef"/></svg>'
    imported = sample_parameters(rectangle_program(),svg,100,100)
    assert imported is not None and imported.reshape(-1,STRIDE)[0,5]==0.


def line_scene(angle, extra=()):
    return dict(objects=[dict(id='line_0',kind='line',orientation=angle),*extra],
                issues=[],uncompiled_relations=[],relations=[],symmetry_axes=[])


@pytest.mark.parametrize('transform,angle',[
    ('',math.pi/2),('translate(7 9) rotate(90)',0.),('translate(12 8) scale(2 3)',math.pi/2),
])
def test_filled_strip_has_a_transformed_axis_and_one_physical_identity(transform,angle):
    svg = f'<svg><g fill="#125689" transform="{transform}"><rect x="10" y="10" width="2" height="30"/></g></svg>'
    shapes = native_scene_geometry(svg)
    assert len(shapes)==1 and shapes[0]['kinds']=={'rect'}
    assert len(shapes[0]['points'])==4 and len(shapes[0]['line_points'])==2
    validate_scene_relations(svg,line_scene(angle))
    with pytest.raises(ValueError,match='missing_related_objects'):
        validate_scene_relations(svg,line_scene(angle+math.pi/2))
    with pytest.raises(ValueError,match='broken_relations'):
        validate_scene_relations(svg,line_scene(angle,[dict(id='line_1',kind='line',orientation=angle)]))
    with pytest.raises(ValueError,match='broken_relations'):
        validate_scene_relations(svg,line_scene(angle,[dict(id='rect_0',kind='rect',side='links')]))


@pytest.mark.parametrize('body',[
    '<rect x="10" y="10" width="2" height="30" fill="none" stroke="black"/>',
    '<rect x="10" y="10" width="20" height="20" fill="black"/>',
])
def test_outlined_frames_and_compact_boxes_cannot_impersonate_a_shaft(body):
    with pytest.raises(ValueError,match='missing_related_objects'):
        validate_scene_relations(f'<svg>{body}</svg>',line_scene(math.pi/2))


def test_strip_axis_alternatives_preserve_independent_footprint_symmetry_checks():
    assertions = description_assertions('Zwei vertikale Linien. Die Form ist vertikal symmetrisch.')
    svg = ('<svg><rect x="10" y="12" width="2" height="30" fill="red"/>'
           '<rect x="68" y="12" width="2" height="30" fill="blue"/></svg>')
    validate_scene_relations(svg,assertions['description_scene'])
    with pytest.raises(ValueError,match='symmetry'):
        validate_scene_relations(svg.replace('x="68" y="12" width="2"',
                                            'x="68" y="12" width="4"'),assertions['description_scene'])


@pytest.mark.parametrize('distance,passed',[(0.,True),(10.,False)])
def test_regional_support_measures_visible_edges_of_a_source_crop(monkeypatch,distance,passed):
    # Synthetic distance fields isolate visibility from renderer/edge heuristics.
    # The same cropped frame must still fail when its visible edges lack support.
    reference = dict(shape=(40,80),edges=True,distance=np.full((40,80),distance))
    monkeypatch.setattr(regional,'edge_evidence',lambda raster:
                        dict(shape=(40,80),edges=True,distance=np.zeros((40,80))))
    svg = ('<svg width="80" height="40" overflow="hidden"><rect x="-.5" y=".5" '
           'width="81" height="39" fill="#dedede" stroke="gray"/></svg>')
    result = regional.regional_fit(reference,np.zeros((40,80,3),np.uint8),svg)
    assert result['supported'] and result['passed'] is passed
    assert result['objects'] and result['objects'][0]['passed'] is passed


def test_chevron_shared_cache_reentry_does_not_duplicate_model_evaluations(monkeypatch):
    image = np.full((12,20,3),255,np.uint8)
    content = '<svg width="20" height="12"><rect width="20" height="12"/></svg>'
    calls = []
    def renderer(svg,width,height):
        calls.append(svg)
        return image.copy()
    def fit(width,height,*,render_fn,**kwargs):
        return dict(svg=content,rendered=render_fn(content,width,height),error=0.)
    monkeypatch.setattr(chevron,'_fit_chevron_panel',fit)
    monkeypatch.setattr(chevron,'pixel_quality',lambda *args:dict(passed=True))
    session = ImageSearch(SearchPolicy(),seed=1,render_budget=8)
    session.bind_reference(image)
    with image_search(session):
        arguments = dict(description='',image=image,render_fn=renderer,error_fn=lambda *args:0.)
        first = chevron.fit_chevron_panel(20,12,**arguments)
        second = chevron.fit_chevron_panel(20,12,**arguments)
    assert first['evaluations']==1 and second['evaluations']==0
    assert session.evaluations==session.renderings==len(calls)==1
    assert session.render_cache_hits==1 and not session.validated


def test_font_refinement_compares_all_alternatives_at_each_measured_label_pose():
    program = dict(objects=[dict(id='rect_0',kind='rect'),
        dict(id='text_0',kind='text',label='Q',font_family='Arial',font_weight=700),
        dict(id='text_1',kind='text',label='X',font_family='Arial',font_weight=700)],relations=[])
    before = copy.deepcopy(program)
    values = np.arange(3*STRIDE,dtype=float).reshape(3,STRIDE)/100
    seen = {1:set(),2:set()}
    for turn in range(2*(len(FONTS)-1)):
        variant,proposal,index = font_neighbor(program,values,turn)
        np.testing.assert_array_equal(proposal,values)
        assert not np.shares_memory(proposal,values)
        for i,obj in enumerate(program['objects']):
            if i!=index:
                assert variant['objects'][i]==obj
        changed = variant['objects'][index]
        assert changed['label']==program['objects'][index]['label']
        seen[index].add((changed['font_family'],changed['font_weight']))
    assert all(fonts==set(FONTS)-{('Arial',700)} for fonts in seen.values())
    assert program==before
    assert font_neighbor(rectangle_program(),values[:1],0) is None


def test_font_refinement_uses_the_same_default_weight_as_the_svg_generator():
    program = dict(objects=[dict(id='text_0',kind='text',label='J')])
    values = np.full((1,STRIDE),.5)
    fonts = set()
    for turn in range(len(FONTS)-1):
        candidate,_,_ = font_neighbor(program,values,turn)
        obj = candidate['objects'][0]
        fonts.add((obj['font_family'],obj['font_weight']))
    assert fonts==set(FONTS)-{('Arial',700)}


def test_an_object_proposal_keeps_measured_peers_layers_and_constraints():
    measured=dict(objects=[dict(id='text_0',kind='text',label='J',font_family='Arial',font_weight=700),
                           dict(id='rect_0',kind='rect')],relations=[],no_gradient=True)
    parameters=np.full((2,STRIDE),.7)
    proposal=dict(objects=[dict(id='rect_0',kind='rect'),
                          dict(id='text_0',kind='text',label='J',font_family='Times New Roman',font_weight=400)],relations=[])
    raw=np.full((2,STRIDE),.2)
    before=copy.deepcopy(measured)
    merged,values,index=transfer_object_proposal((measured,parameters),proposal,raw,1)
    assert index==0 and merged['no_gradient'] and merged['objects'][1]==before['objects'][1]
    assert [obj['id'] for obj in merged['objects']]==['text_0','rect_0']
    assert merged['objects'][0]['font_family']=='Times New Roman'
    assert merged['objects'][0]['font_weight']==400
    np.testing.assert_array_equal(values[0],raw[1])
    np.testing.assert_array_equal(values[1],parameters[1])
    assert measured==before and not np.shares_memory(values,parameters)
    proposal['objects'][1]['label']='X'
    assert transfer_object_proposal((measured,parameters),proposal,raw,1) is None
    proposal['objects'][1]['label']='J'
    proposal['objects'][0]['kind']='circle'
    assert transfer_object_proposal((measured,parameters),proposal,raw,1) is None


def test_a_thin_label_observes_its_paint_instead_of_the_antialiased_average():
    # The component is mostly antialiasing, with only three fully painted
    # pixels. Its median is 110; its actual native paint is 85.
    image=np.full((24,32,3),255,np.uint8)
    image[8:16,12:14]=110
    image[10:13,12]=85
    starts=hypotheses(image,'Beschriftung "Z".',np.random.default_rng(17))
    assert starts
    for program,values in starts:
        index=next(i for i,obj in enumerate(program['objects']) if obj['kind']=='text')
        np.testing.assert_allclose(values[index,6:9],np.full(3,85/255))


@pytest.mark.parametrize('label',['',' Beschriftung "F".'])
def test_local_circle_axis_does_not_impose_mirror_symmetry_on_a_label(label):
    text = 'Ein Kreis und eine Linie.'+label+' Der Griff liegt auf einer Symmetrieachse des Kreises.'
    assertions = description_assertions(text)
    scene = assertions['description_scene']
    assert scene['symmetry_axes']==[] and 'symmetry' not in scene['uncompiled_relations']
    assert any(r['kind']=='axial' for r in scene['relations'])
    # A generic slanted diameter, including a line continuing under the fill.
    svg = '<svg><line x1="4" y1="4" x2="30" y2="30"/><circle cx="30" cy="30" r="12"/></svg>'
    validate_scene_relations(svg,scene)
    with pytest.raises(ValueError,match='broken_relations'):
        shifted = svg.replace('y1="4"','y1="9"').replace('y2="30"','y2="35"')
        validate_scene_relations(shifted,scene)


def test_an_axial_claim_with_ambiguous_circles_remains_unresolved():
    text = 'Zwei Kreise und eine Linie. Der Griff liegt auf einer Symmetrieachse des Kreises.'
    scene = description_assertions(text)['description_scene']
    assert 'symmetry' in scene['uncompiled_relations']
    assert not any(r['kind']=='axial' for r in scene['relations'])


def test_axial_relation_is_preserved_by_general_parameter_proposals():
    from src.imageConverterDraftSearch import declared_program
    from src.iCCModules.imageCompositeConverterSceneProgram import program_svg, geometry, relation_error
    program = declared_program('Ein Kreis und eine Linie. Der Griff liegt auf einer Symmetrieachse des Kreises.')
    values = np.array([[.2,.3,.2,.3,.1,.1,*([.5]*11)],
                       [.8,.7,.3,.4,.13,.1,*([.5]*11)]])
    shapes = geometry(program,values,120,100)
    assert relation_error(program,shapes,120,100)<1e-12
    validate_scene_relations(program_svg(program,values,120,100),program['description_scene'])


def test_no_text_error_remains_specific_when_geometry_is_incomplete():
    assertions = description_assertions('Ein Kreis und eine Linie ohne Text. Der Griff liegt auf einer Symmetrieachse des Kreises.')
    with pytest.raises(ValueError,match='unexpected_text_in_svg'):
        validate_svg_assertions('<svg><circle r="10"/><text>X</text></svg>',assertions)


@pytest.mark.parametrize('container',['defs','clipPath','mask','symbol','pattern','marker'])
def test_horizontal_bar_checker_requires_visible_paint_even_with_hidden_red_geometry(container):
    assertions=dict(horizontal_bar='red')
    line='<line x1="1" y1="8" x2="20" y2="8"/>'
    visible='<g stroke="red">'+line+'</g>'
    validate_svg_assertions('<svg>'+visible+'</svg>',assertions)
    hidden=f'<{container}>'+visible+f'</{container}>'
    with pytest.raises(ValueError,match='missing_described_horizontal_bar'):
        validate_svg_assertions('<svg>'+hidden+'<g stroke="blue">'+line+'</g></svg>',assertions)


def test_rejected_ir_proposals_record_the_actual_contract_error(monkeypatch):
    monkeypatch.setattr(registration,'contain_observed_svg',lambda svg,image:svg)
    def forbidden(*args):
        pytest.fail('a rejected inventory must never reach the renderer')
    result = registration.register_description_ir([],image=np.zeros((20,20,3),np.uint8),
        description='Ein Kreis.',svg_fn=lambda ir:'<svg width="20" height="20"><rect width="5" height="6"/></svg>',
        render_fn=forbidden,error_fn=forbidden,max_evaluations=1,seed=1)
    assert result['no_valid_candidate'] and result['evaluations']==0
    assert result['rejection_reasons']
    assert sum(result['rejection_reasons'].values())==result['rejected_candidates']
