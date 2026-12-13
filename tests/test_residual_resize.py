import numpy as np
import pytest

from src import imageConverterResidualResize as residual
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
from src.imageConverterTemplateTopology import TemplateTopology


def test_signed_residual_proposes_shrink_for_an_oversized_form():
    y,x=np.mgrid[:48,:48]
    def image(radius):
        ink=np.exp(-((x-24)**2+(y-24)**2)/(2*radius**2))
        return np.repeat((255*(1-ink))[...,None],3,axis=2)
    step=residual.residual_scale(image(7),image(8),np.array([24,24]),np.array([[8,8],[40,40]]))
    assert step is not None and -1/32<=step<0


def test_identical_or_flat_rasters_do_not_invent_a_resize():
    target=np.full((20,20,3),255,dtype=np.uint8)
    assert residual.residual_scale(target,target,[10,10],np.array([[3,3],[17,17]])) is None


@pytest.mark.parametrize('transform',['','translate(3 2) scale(1.2 .8)','rotate(17 20 20)'])
def test_resizing_a_frame_moves_its_diagonals_and_only_the_attached_shaft_end(monkeypatch,transform):
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><g transform="{transform}">'
         '<rect x="12" y="12" width="16" height="16" fill="silver" stroke="gray"/>'
         '<line x1="12" y1="12" x2="28" y2="28" stroke="gray"/>'
         '<line x1="12" y1="28" x2="28" y2="12" stroke="gray"/>'
         '<line x1="20" y1="5" x2="20" y2="12" stroke="gray"/></g></svg>')
    monkeypatch.setattr(residual,'residual_scale',lambda *a:-.05)
    pixels=np.full((64,64,3),255,dtype=np.uint8)
    candidate,report=residual.residual_resize(svg,pixels,pixels,0)
    before=native_scene_geometry(svg,viewport=(64,64))
    after=native_scene_geometry(candidate,viewport=(64,64))
    assert len(after)==len(before)==4
    center=before[0]['center']
    expected=center+.95*(before[0]['points']-center)
    np.testing.assert_allclose(after[0]['points'],expected,atol=1e-8)
    for i in (1,2):
        np.testing.assert_allclose(after[i]['points'],center+.95*(before[i]['points']-center),atol=1e-8)
    np.testing.assert_allclose(after[3]['points'][0],before[3]['points'][0],atol=1e-8)
    np.testing.assert_allclose(after[3]['points'][1],center+.95*(before[3]['points'][1]-center),atol=1e-8)
    assert not TemplateTopology(svg,64,64).error(candidate)
    assert report['changed_parts']==4
    assert 'data-residual-key' not in candidate


def test_proposal_keeps_native_gradient_and_never_rasterizes_the_svg(monkeypatch):
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
         '<defs><linearGradient id="g" gradientUnits="userSpaceOnUse"><stop stop-color="gray"/>'
         '<stop offset="1" stop-color="white"/></linearGradient></defs>'
         '<rect x="10" y="10" width="20" height="20" fill="url(#g)"/></svg>')
    monkeypatch.setattr(residual,'residual_scale',lambda *a:-.025)
    pixels=np.full((40,40,3),255,dtype=np.uint8)
    candidate,_=residual.residual_resize(svg,pixels,pixels,0)
    assert 'url(#g)' in candidate and 'userSpaceOnUse' in candidate
    assert '<image' not in candidate and 'base64' not in candidate
