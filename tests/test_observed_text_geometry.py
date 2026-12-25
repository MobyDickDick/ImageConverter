"""Observed glyph ink must not be confused with its advance or baseline."""
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterTextGeometry import parameters_from_ink_box


@pytest.mark.parametrize('label,family,weight', [('R','Arial',400),('K','Arial',700),
    ('CO2','Times New Roman',400),('rH','Courier New',700)])
def test_observed_ink_box_reconstructs_rendered_native_text_extent(label,family,weight):
    from src.imageConverterSample import render_svg
    from src.iCCModules.imageCompositeConverterSceneProgram import program_svg, STRIDE
    width,height = 160,100
    source = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
              '<rect width="160" height="100" fill="white"/>'
              f'<text x="80" y="70" text-anchor="middle" font-size="36" '
              f'font-family="{family}" font-weight="{weight}" fill="black">{label}</text></svg>')
    def ink_box(svg):
        pixels = render_svg(svg,width,height)
        y,x = np.where(pixels.min(axis=2)<128)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    observed = ink_box(source)
    p = parameters_from_ink_box(label,observed,width,height,family,weight)
    values = np.full((1,STRIDE),.5)
    values[0,:4] = p
    values[0,6:9] = 0.
    program = dict(objects=[dict(id='label',kind='text',label=label,
                   font_family=family,font_weight=weight)],relations=[],paint_claims=[],
                   no_gradient=True,outline=False)
    candidate = program_svg(program,values,width,height)
    np.testing.assert_allclose(ink_box(candidate),observed,atol=1.)


@pytest.mark.parametrize('box', [[1,2,1,8],[3,2,1,8],[1,2,8,float('nan')]])
def test_empty_or_nonfinite_observed_ink_box_is_rejected(box):
    with pytest.raises(ValueError):
        parameters_from_ink_box('R',box,80,60)
