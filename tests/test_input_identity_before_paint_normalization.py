"""Prepared counterexamples for identity checks before private paint normalization."""
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters


@pytest.mark.parametrize('project',[False,True])
def test_duplicate_id_on_a_gradient_stop_cannot_become_a_unique_shape_id(project):
    source=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
            '<defs><linearGradient id="paint">'
            '<stop id="circle_0" offset="0" stop-color="#ff0000"/>'
            '<stop offset="1" stop-color="#aa0000"/></linearGradient></defs>'
            '<circle id="circle_1" cx="70" cy="50" r="5" fill="url(#paint)"/>'
            '<circle cx="40" cy="50" r="5" fill="url(#paint)"/>'
            '<circle id="circle_0" cx="20" cy="50" r="5" fill="url(#paint)"/></svg>')
    program=dict(objects=[dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle'),dict(id='circle_2',kind='circle')],
                 relations=[],paint_claims=[],outline=False,no_gradient=False)
    values=sample_parameters(program,source,100,100,project=project)
    assert values is not None
    # circle_1 is bound first. circle_0 is ambiguous and must then use
    # the first anonymous candidate, not the apparently unique cx=20 figure.
    rows=values.reshape(3,STRIDE)
    assert np.allclose(rows[:,0],[.4,.7,.2])
    assert np.allclose(rows[:,6:9],[[1.,0.,0.]]*3)
    assert np.allclose(rows[:,12:15],[[170/255,0.,0.]]*3)
    assert np.allclose(rows[:,15],1.)
