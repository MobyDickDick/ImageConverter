"""Observed rims initialize SVG centerlines rather than outer pixel boxes."""
import numpy as np
import pytest

from src.imageConverterDraftSearch import rectangle_rim_geometry
from tools.run_plan_b_variations import render,measure_quality


@pytest.mark.parametrize('size',[48,80,128])
def test_observed_rectangle_rim_recovers_native_centerline(size):
    x,y,w,h,sw = np.array([.12,.13,.76,.73,.025])*size
    fill,rim,background = np.array([217.,232.,224.]),np.array([90.,115.,87.]),np.full(3,255.)
    def svg(geometry):
        cx,cy,W,H,stroke = geometry
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
                f'<rect width="{size}" height="{size}" fill="white"/>'
                f'<rect x="{cx-W/2}" y="{cy-H/2}" width="{W}" height="{H}" '
                f'fill="#e0e8d9" stroke="#57735a" stroke-width="{stroke}"/></svg>')
    image = render(svg((x+w/2,y+h/2,w,h,sw)),size,size)
    mask = np.max(abs(image.astype(float)-background),axis=2)>25
    yy,xx = np.where(mask)
    bounds = (xx.min(),yy.min(),np.ptp(xx)+1,np.ptp(yy)+1)
    fitted = rectangle_rim_geometry(image,bounds,fill,rim,background)
    assert fitted is not None
    np.testing.assert_allclose(fitted,(x+w/2,y+h/2,w,h,sw),atol=.5)
    assert measure_quality(image,svg(fitted))['satisfactory']


def test_flat_surface_does_not_invent_a_measurable_rim():
    image = np.full((24,24,3),200,np.uint8)
    assert rectangle_rim_geometry(image,(4,4,16,16),np.full(3,200.),np.full(3,200.),np.full(3,255.)) is None
