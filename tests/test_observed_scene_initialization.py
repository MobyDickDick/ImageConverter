"""Prepared general starts and complete native-scene acceptance witnesses."""
import copy
import json

import numpy as np
import pytest

from src.imageConverterDraftSearch import declared_program,hypotheses
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,geometry
from src.iCCModules.imageCompositeConverterSceneInitialization import observed_scene_proposals


@pytest.mark.parametrize('kind,side,turns',[
    ('square','Unten',0),('rect','Unten',0),('square','Links',1),('rect','Oben',2),
])
def test_residual_strokes_preserve_measured_free_ends_and_declared_parent(monkeypatch,kind,side,turns):
    import src.imageConverterDraftSearch as drafts
    noun='Quadrat' if kind=='square' else 'Rechteck'
    program=declared_program(f'Ein {noun}. {side} am {noun} befindet sich eine Linie.')
    image=np.full((56,56,3),255,dtype='uint8')
    image[8:28,10:30]=230
    image[8:28,10]=100; image[8:28,29]=100
    image[8,10:30]=100; image[27,10:30]=100
    image[28:45,19:21]=120
    values=np.full((2,STRIDE),.5)
    values[0,:6]=[20/56,18/56,20/56,20/56,0,1/5.6]
    values[1,:6]=[.8,.7,.1,.1,0,1/5.6]
    image=np.rot90(image,-turns).copy()
    for _ in range(turns):
        values[0,:2]=[1-values[0,1],values[0,0]]
        values[0,4]=(values[0,4]+.25)%1
    original=values.copy(); original_program=copy.deepcopy(program)
    monkeypatch.setattr(drafts,'hypotheses',lambda *args:[(program,values)])
    proposals=observed_scene_proposals(program,image,'ignored by prepared hypotheses')
    assert proposals
    observed=np.asarray(proposals[0]).reshape(2,STRIDE)
    np.testing.assert_array_equal(observed[0],original[0])
    shapes=geometry(program,observed,56,56)
    np.testing.assert_allclose(shapes[program['objects'][0]['id']]['center'],original[0,:2]*56,atol=1e-8)
    expected=np.array([20.,45.])
    for _ in range(turns):
        expected=[56-expected[1],expected[0]]
    assert min(np.linalg.norm(point-expected) for point in shapes['line_0']['points'])<1
    assert shapes['line_0']['stroke']==pytest.approx(2,abs=.2)
    np.testing.assert_allclose(observed[1,9:12],120/255)
    np.testing.assert_array_equal(values,original)
    assert program==original_program


def test_undeclared_image_components_never_expand_or_replace_the_inventory(monkeypatch):
    import src.imageConverterDraftSearch as drafts
    program=declared_program('Ein Quadrat.')
    alien=declared_program('Ein Kreis und eine Linie.')
    monkeypatch.setattr(drafts,'hypotheses',lambda *args:[(alien,np.full((2,STRIDE),.5))])
    assert observed_scene_proposals(program,np.full((48,48,3),255,dtype='uint8'),'Ein Quadrat.')==[]


@pytest.mark.parametrize('scale,turns',[(1,0),(1,1),(2,0)])
def test_solid_surface_is_proposed_separately_from_a_connected_thin_stroke(scale,turns):
    # Three connected foreground columns survive a 3x3 erosion. The surface
    # must still receive an independent analytic rectangle start, not the
    # bounding box of the complete body-plus-stroke silhouette.
    image=np.full((76,48,3),255,dtype='uint8')
    image[9:37,8:40]=[207,213,201]
    image[9:37,8]=[116,124,114]; image[9:37,39]=[116,124,114]
    image[9,8:40]=[116,124,114]; image[36,8:40]=[116,124,114]
    image[37:68,22:25]=[134,139,132]
    image=np.repeat(np.repeat(image,scale,axis=0),scale,axis=1)
    image=np.rot90(image,turns).copy()
    original=image.copy()
    description='Ein Rechteck und eine Linie.'
    candidates=hypotheses(image,description,np.random.default_rng(19))
    h,w=image.shape[:2]
    center=np.array([24.,23.])*scale
    extent=np.array([32.,28.])*scale
    if turns:
        center=np.array([center[1],48*scale-center[0]])
        extent=extent[::-1]
    poses=[]
    for program,values in candidates:
        assert [obj['kind'] for obj in program['objects']]==['rect','line']
        poses.append(np.r_[values[0,:2]*[w,h],values[0,2:4]*[w,h]])
    assert any(np.max(abs(pose-np.r_[center,extent]))<=scale for pose in poses),poses
    np.testing.assert_array_equal(image,original)


@pytest.mark.parametrize('shape,scale,phase,fill',[
    ('square',1,0,'#e7e7e7'),('rect',1,.5,'#c9d5cf'),('square',2,.25,'#d8e0d5'),
])
def test_general_runtime_fits_independent_attached_primitives_without_named_fitters(monkeypatch,tmp_path,shape,scale,phase,fill):
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,validate_svg_assertions
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration,configured_image_search
    from tests.test_description_registration_search import render
    width,height=48*scale,76*scale
    body_width=28 if shape=='square' else 32
    source=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 48 76">'
            f'<rect x="{7+phase}" y="9" width="{body_width}" height="28" fill="{fill}" stroke="#727c74" stroke-width="1.5"/>'
            f'<line x1="{7+phase+body_width/2}" y1="37" x2="{7+phase+body_width/2}" y2="68" stroke="#848b86" stroke-width="2"/></svg>')
    image=render(source,width,height)
    noun='Quadrat' if shape=='square' else 'Rechteck'
    description=f'Ein {noun}. Unten am {noun} befindet sich eine vertikale Linie.'
    monkeypatch.setattr(runtime,'fit_square_stem',lambda *a,**k:None)
    monkeypatch.setattr(runtime,'scene_reconstruction_fitters',lambda:())
    artifacts=[]; params={}
    with search_configuration(mode='portfolio',adaptive=True,seed=41,budget=384,seconds=30,max_seconds=30):
        with configured_image_search('independent') as session:
            session.description_assertions=description_assertions(description)
            result=runtime.runNonCompositeIterationImpl(mode='auto',params=params,stripe_strategy=None,
                semantic_mode_visual_override=False,width=width,height=height,base_name='independent',description=description,
                perc_img=image,img_path='independent.png',print_fn=lambda *a:None,
                render_embedded_raster_svg_fn=lambda _:None,build_gradient_stripe_svg_fn=lambda *a,**k:None,
                build_gradient_stripe_validation_log_lines_fn=lambda **_:[],write_validation_log_fn=lambda _:None,
                render_svg_to_numpy_fn=render,record_render_failure_fn=lambda *a,**k:None,
                write_attempt_artifacts_fn=lambda svg,raster:artifacts.append((svg,raster)),
                calculate_error_fn=lambda a,b:float(abs(a.astype(float)-b).mean()))
            assert result is not None and artifacts
            svg,raster=artifacts[-1]
            quality=pixel_quality(image,raster)
            (tmp_path/'source.svg').write_text(source,encoding='utf-8')
            (tmp_path/'result.svg').write_text(svg,encoding='utf-8')
            (tmp_path/'report.json').write_text(json.dumps(dict(quality=quality,search=params['primitive_evolution']),indent=2),encoding='utf-8')
            validate_svg_assertions(svg,description_assertions(description))
            assert quality['passed'],quality
            assert session.validated
            assert params['primitive_evolution']['operators'].get('observed_initialization',0)>0

