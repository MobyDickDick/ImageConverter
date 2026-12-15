"""Prepared identity/paint matrix; XML and parameter checks, no rendering."""
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters


def document(stop_count,identity):
    stop_id='circle_0' if identity=='duplicate' else 'paint_stop'
    middle='<stop offset=".5" stop-color="#aa0000"/>' if stop_count==3 else ''
    first_id=' id="circle_1"' if identity!='absent' else ''
    second_id=' id="circle_0"' if identity!='absent' else ''
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<defs><linearGradient id="paint">'
            f'<stop id="{stop_id}" offset="0" stop-color="#ff0000"/>{middle}'
            '<stop offset="1" stop-color="#550000"/></linearGradient></defs>'
            f'<circle{first_id} cx="70" cy="50" r="5" fill="url(#paint)"/>'
            f'<circle{second_id} cx="20" cy="50" r="5" fill="url(#paint)"/></svg>')


@pytest.mark.parametrize('identity',['unique','duplicate','absent'])
@pytest.mark.parametrize('stop_count',[2,3])
@pytest.mark.parametrize('project',[False,True])
def test_original_identity_is_preserved_in_normal_and_projected_gradient_import(identity,stop_count,project):
    program=dict(objects=[dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle')],
                 relations=[],paint_claims=[],outline=False,no_gradient=False)
    values=sample_parameters(program,document(stop_count,identity),100,100,project=project)
    if stop_count==3 and not project:
        # Unsupported representation must remain rejected without projection.
        assert values is None
        return
    assert values is not None
    rows=values.reshape(2,STRIDE)
    expected_x=[.2,.7] if identity!='absent' else [.7,.2]
    assert np.allclose(rows[:,0],expected_x)
    assert np.allclose(rows[:,1],.5)
    if stop_count==2:
        # project=True must not flatten an already supported gradient.
        assert np.allclose(rows[:,6:9],[[1.,0.,0.]]*2)
        assert np.allclose(rows[:,12:15],[[85/255,0.,0.]]*2)
        assert np.allclose(rows[:,15],1.)
    else:
        # This is the early return of the explicit projection path.
        assert np.allclose(rows[:,6:9],[[170/255,0.,0.]]*2)
        assert np.allclose(rows[:,12:15],rows[:,6:9])
        assert np.allclose(rows[:,15],.5)
