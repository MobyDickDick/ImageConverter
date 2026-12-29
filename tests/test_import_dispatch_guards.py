"""Prepared negative identity cases and complementary runtime dispatch checks."""
import inspect
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters
from test_ac0301_search_path import DESCRIPTION


def circle_program(count):
    return dict(objects=[dict(id=f'circle_{i}',kind='circle') for i in range(count)],
                relations=[],paint_claims=[],outline=False,no_gradient=True)


@pytest.mark.parametrize('project',[False,True])
def test_duplicate_svg_id_does_not_become_unique_after_consuming_one_candidate(project):
    program=circle_program(3)
    source=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<circle id="circle_1" cx="70" cy="50" r="5" fill="red"/>'
            '<circle cx="20" cy="50" r="5" fill="red"/>'
            '<circle id="circle_1" cx="40" cy="50" r="5" fill="red"/></svg>')
    values=sample_parameters(program,source,100,100,project=project)
    assert values is not None
    assert np.allclose(values.reshape(3,STRIDE)[:,0],[.7,.2,.4])


def test_missing_svg_ids_keep_the_geometric_import_available():
    source=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<circle cx="20" cy="50" r="5" fill="red"/>'
            '<circle cx="70" cy="50" r="5" fill="red"/></svg>')
    values=sample_parameters(circle_program(2),source,100,100,project=True)
    assert values is not None
    assert np.allclose(values.reshape(2,STRIDE)[:,0],[.2,.7])


def test_matching_svg_id_cannot_change_the_required_primitive_kind():
    source=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<rect id="circle_0" x="10" y="10" width="20" height="30" fill="red"/>'
            '<circle id="rect_0" cx="70" cy="50" r="5" fill="red"/></svg>')
    program=dict(objects=[dict(id='circle_0',kind='circle'),dict(id='rect_0',kind='rect')],
                 relations=[],paint_claims=[],outline=False,no_gradient=True)
    values=sample_parameters(program,source,100,100,project=True)
    assert values is not None
    values=values.reshape(2,STRIDE)
    assert np.isclose(values[0,0],.7) and np.isclose(values[1,0],.2)


def test_actual_ac0301_runtime_enters_shared_search_without_any_native_fitter(monkeypatch):
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules import imageCompositeConverterPrimitiveEvolution as population
    from src.iCCModules import imageCompositeConverterSceneInitialization as starts
    from src.iCCModules import imageCompositeConverterModelSelection as selection
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    monkeypatch.setattr(portfolio,'settings',lambda:None)
    monkeypatch.setattr(adaptive,'current_search',lambda:None)
    monkeypatch.setattr(selection,'current_search',lambda:None)
    class ReachedSharedSearch(Exception):
        pass
    seen=[]
    def initial(program,image):
        seen.append(program)
        return np.full(len(program['objects'])*STRIDE,.5)
    def evolution(image,description,renderer,**kwargs):
        assert description==DESCRIPTION
        assert kwargs['initial_parameters'] is not None
        raise ReachedSharedSearch()
    monkeypatch.setattr(starts,'observed_scene_parameters',initial)
    monkeypatch.setattr(starts,'observed_scene_proposals',lambda *args,**kwargs:pytest.fail('raster hypotheses reached'))
    monkeypatch.setattr(population,'evolve_primitives',evolution)
    monkeypatch.setattr(selection.ModelSelection,'run',lambda *args:pytest.fail('native fitter detour'))
    args={name:None for name in inspect.signature(runtime.runNonCompositeIterationImpl).parameters}
    args.update(mode='non_composite',params={},width=100,height=100,base_name='anonymous',
                description=DESCRIPTION,perc_img=np.zeros((100,100,3),dtype=np.uint8),
                print_fn=lambda *args:None,write_validation_log_fn=lambda *args:None,
                render_svg_to_numpy_fn=lambda *args:pytest.fail('real renderer reached'),
                calculate_error_fn=lambda *args:pytest.fail('pixel comparison reached'))
    with pytest.raises(ReachedSharedSearch):
        runtime.runNonCompositeIterationImpl(**args)
    assert len(seen)==1
    assert sorted(o['kind'] for o in seen[0]['objects'])==['circle','triangle']
    assert any(r['kind']=='vertices_on_circle' for r in seen[0]['relations'])



def test_projected_unsupported_gradient_keeps_identity_before_its_early_return():
    source=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<defs><linearGradient id="paint"><stop offset="0" stop-color="#ff0000"/>'
            '<stop offset=".5" stop-color="#aa0000"/><stop offset="1" stop-color="#550000"/>'
            '</linearGradient></defs>'
            '<circle id="circle_1" cx="70" cy="50" r="5" fill="url(#paint)"/>'
            '<circle id="circle_0" cx="20" cy="50" r="5" fill="url(#paint)"/></svg>')
    program=circle_program(2)
    assert sample_parameters(program,source,100,100,project=False) is None
    values=sample_parameters(program,source,100,100,project=True)
    assert values is not None
    assert np.allclose(values.reshape(2,STRIDE)[:,0],[.2,.7])
    rows=values.reshape(2,STRIDE)
    assert np.allclose(rows[:,6:9],[[170/255,0.,0.]]*2)
    assert np.allclose(rows[:,12:15],rows[:,6:9])
    assert np.allclose(rows[:,15],.5)
