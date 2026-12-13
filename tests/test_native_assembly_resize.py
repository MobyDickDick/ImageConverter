"""Prepared coverage for independently sized native subassemblies."""
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterResidualResize import native_resize
from src.imageConverterTemplateTopology import TemplateTopology
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry


SCENE = ('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="100">'
         '<rect x="5" y="5" width="60" height="30" fill="silver" stroke="gray"/>'
         '<rect x="30" y="60" width="20" height="20" fill="silver" stroke="gray"/>'
         '<line x1="30" y1="60" x2="50" y2="80" stroke="gray"/>'
         '<line x1="30" y1="80" x2="50" y2="60" stroke="gray"/>'
         '<line x1="40" y1="35" x2="40" y2="60" stroke="gray"/></svg>')


def test_smaller_assembly_receives_each_signed_size_step_without_residual_pixels():
    reports = [native_resize(SCENE,80,100,turn)[1] for turn in range(16)]
    parts = {r['part'] for r in reports}
    assert len(parts) == 2
    for part in parts:
        scales = [r['scale'] for r in reports if r['part']==part]
        assert len(scales) == 8
        assert all(scales[i]<1<scales[i+1] for i in range(0,8,2))
        assert min(scales)>=.92 and max(scales)<=1.08


@pytest.mark.parametrize('turn',[1,3,5,7,9,11,13,15])
@pytest.mark.parametrize('transform',['','translate(3 2) scale(.8)','rotate(7 40 50)'])
def test_small_square_resize_preserves_diagonals_and_moves_only_near_connector_end(turn,transform):
    scene=SCENE.replace('><rect',f'><g transform="{transform}"><rect',1).replace('</svg>','</g></svg>')
    candidate,report = native_resize(scene,80,100,turn)
    before = native_scene_geometry(scene,viewport=(80,100))
    after = native_scene_geometry(candidate,viewport=(80,100))
    center = before[1]['center']
    np.testing.assert_allclose(after[0]['points'],before[0]['points'])
    for index in (1,2,3):
        np.testing.assert_allclose(after[index]['points'],
                                  center+report['scale']*(before[index]['points']-center))
    np.testing.assert_allclose(after[4]['points'][0],before[4]['points'][0])
    np.testing.assert_allclose(after[4]['points'][1],
                              center+report['scale']*(before[4]['points'][1]-center))
    assert not TemplateTopology(scene,80,100).error(candidate)
    assert len(list(ET.fromstring(candidate).iter()))==len(list(ET.fromstring(scene).iter()))


def test_native_sweep_reuses_transformed_geometry_and_user_space_gradient():
    scene = SCENE.replace('<rect x="30"', '<rect transform="translate(0 0)" x="30"')
    scene = scene.replace('fill="silver"', 'fill="url(#paint)"')
    scene = scene.replace('><rect', '><defs><linearGradient id="paint" gradientUnits="userSpaceOnUse">'
                          '<stop stop-color="gray"/><stop offset="1" stop-color="white"/>'
                          '</linearGradient></defs><rect',1)
    candidate,_ = native_resize(scene,80,100,1)
    assert 'userSpaceOnUse' in candidate and 'url(#paint)' in candidate
    assert '<image' not in candidate and 'data-residual-key' not in candidate
