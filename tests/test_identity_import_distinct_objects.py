"""Prepared false-positive controls with distinct geometry and paint per object."""
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters


def source_svg(identity,reverse,stop_counts,mirror):
    red_count,blue_count=stop_counts
    stop_id='circle_0' if identity=='duplicate' else 'red_stop'
    red_middle='<stop offset=".5" stop-color="#aa0000"/>' if red_count==3 else ''
    blue_middle='<stop offset=".5" stop-color="#000066"/>' if blue_count==3 else ''
    defs=('<defs><linearGradient id="red_paint" x2="1" y2="0">'
          f'<stop id="{stop_id}" offset="0" stop-color="#ff0000"/>{red_middle}'
          '<stop offset="1" stop-color="#550000"/></linearGradient>'
          '<linearGradient id="blue_paint" x2="0" y2="1">'
          f'<stop offset="0" stop-color="#0000cc"/>{blue_middle}'
          '<stop offset="1" stop-color="#000000"/></linearGradient></defs>')
    red_id=' id="circle_1"' if identity!='absent' else ''
    blue_id=' id="circle_0"' if identity!='absent' else ''
    red_x,blue_x=(30,80) if mirror else (70,20)
    circles=[f'<circle{red_id} cx="{red_x}" cy="30" r="9" fill="url(#red_paint)"/>',
             f'<circle{blue_id} cx="{blue_x}" cy="60" r="4" fill="url(#blue_paint)"/>']
    if reverse:
        circles.reverse()
    return '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'+defs+''.join(circles)+'</svg>'


@pytest.mark.parametrize('identity',['unique','duplicate','absent'])
@pytest.mark.parametrize('reverse',[False,True])
@pytest.mark.parametrize('mirror',[False,True])
@pytest.mark.parametrize('stop_counts',[(2,2),(2,3),(3,2)])
@pytest.mark.parametrize('project',[False,True])
def test_import_keeps_each_objects_geometry_paint_and_mode_together(identity,reverse,mirror,stop_counts,project):
    program=dict(objects=[dict(id='circle_0',kind='circle'),dict(id='circle_1',kind='circle')],
                 relations=[],paint_claims=[],outline=False,no_gradient=False)
    values=sample_parameters(program,source_svg(identity,reverse,stop_counts,mirror),100,100,project=project)
    if 3 in stop_counts and not project:
        assert values is None
        return
    assert values is not None
    rows=values.reshape(2,STRIDE)
    # Expectations are specified per physical figure, not read back from XML
    # or computed using the importer under test.
    red=dict(position=[.3 if mirror else .7,.3],size=[.18,.18],start=[1.,0.,0.],end=[85/255,0.,0.],angle=0.)
    blue=dict(position=[.8 if mirror else .2,.6],size=[.08,.08],start=[0.,0.,204/255],end=[0.,0.,0.],angle=.25)
    for figure,count,mean in [(red,stop_counts[0],[170/255,0.,0.]),
                              (blue,stop_counts[1],[0.,0.,102/255])]:
        if count==3:
            figure.update(start=mean,end=mean,mode=.5)
        else:
            figure['mode']=1.
    expected=[blue,red] if identity!='absent' or reverse else [red,blue]
    for row,figure in zip(rows,expected):
        assert np.allclose(row[:2],figure['position'])
        assert np.allclose(row[2:4],figure['size'])
        assert np.allclose(row[6:9],figure['start'])
        assert np.allclose(row[12:15],figure['end'])
        assert np.isclose(row[15],figure['mode'])
        if figure['mode']==1.:
            assert np.isclose(row[16],figure['angle'])
