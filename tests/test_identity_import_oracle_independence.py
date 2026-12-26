"""Prepared controls that decouple physical paint from declaration identity/order."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE,sample_parameters
from test_identity_import_distinct_objects import source_svg


@pytest.mark.parametrize('swap_color_ids',[False,True])
@pytest.mark.parametrize('reverse_program',[False,True])
@pytest.mark.parametrize('stop_count',[2,3])
def test_import_follows_declared_identity_and_program_order_not_a_color_convention(swap_color_ids,reverse_program,stop_count):
    root=ET.fromstring(source_svg('unique',False,(stop_count,stop_count),False))
    red_id,blue_id=('circle_0','circle_1') if swap_color_ids else ('circle_1','circle_0')
    for node in root.findall('{*}circle'):
        node.set('id',red_id if node.get('fill')=='url(#red_paint)' else blue_id)
    order=['circle_1','circle_0'] if reverse_program else ['circle_0','circle_1']
    program=dict(objects=[dict(id=key,kind='circle') for key in order],
                 relations=[],paint_claims=[],outline=False,no_gradient=False)
    values=sample_parameters(program,ET.tostring(root,encoding='unicode'),100,100,project=True)
    assert values is not None
    rows=values.reshape(2,STRIDE)
    red_start,red_end=([1.,0.,0.],[85/255,0.,0.]) if stop_count==2 else ([170/255,0.,0.],[170/255,0.,0.])
    blue_start,blue_end=([0.,0.,204/255],[0.,0.,0.]) if stop_count==2 else ([0.,0.,102/255],[0.,0.,102/255])
    # Bind physical, independently specified figures to the chosen declarations.
    # Program order is varied independently of source drawing order and paint.
    expected={red_id:([.7,.3,.18,.18],red_start,red_end),
              blue_id:([.2,.6,.08,.08],blue_start,blue_end)}
    for row,key in zip(rows,order):
        geometry,start,end=expected[key]
        assert np.allclose(row[:4],geometry)
        assert np.allclose(row[6:9],start)
        assert np.allclose(row[12:15],end)
        assert np.isclose(row[15],1. if stop_count==2 else .5)
