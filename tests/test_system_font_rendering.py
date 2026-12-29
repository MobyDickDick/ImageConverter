"""Installed font measurements must agree with independently rendered SVGs."""
import numpy as np
import pytest

from src.iCCModules import imageCompositeConverterSystemFonts as fonts
from tools.evaluate_svg_text_baseline import render_librsvg


@pytest.mark.parametrize('family', ['Arial', 'Times New Roman', 'Courier New'])
@pytest.mark.parametrize('weight', [400, 700])
def test_installed_fonts_match_independent_svg_pixels(family, weight):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="80" height="64">'
           '<defs><clipPath id="crop"><rect x="4" y="3" width="72" height="57"/></clipPath></defs>'
           '<g clip-path="url(#crop)" transform="translate(1.25 -0.5)">'
           '<rect x="9" y="7" width="60" height="48" fill="#4488cc" opacity="0.3"/>'
           f'<text x="38" y="44" text-anchor="middle" font-family="{family}" '
           f'font-weight="{weight}" font-size="29.3" fill="#553377">RK</text></g></svg>')
    actual = fonts.render_system_fonts(svg, 80, 64)
    if actual is None:
        pytest.skip('Optional installed librsvg/Cairo libraries unavailable')
    expected = render_librsvg(svg, 80, 64)
    np.testing.assert_array_equal(actual, expected)


def test_missing_system_font_renderer_allows_existing_fallback(monkeypatch):
    monkeypatch.setattr(fonts, '_libraries', lambda: None)
    assert fonts.render_system_fonts('<svg/>', 16, 16) is None


def test_invalid_svg_is_rejected_by_system_font_renderer():
    if fonts._libraries() is None:
        pytest.skip('Optional installed librsvg/Cairo libraries unavailable')
    with pytest.raises(ValueError, match='Invalid SVG'):
        fonts.render_system_fonts('<svg', 16, 16)


@pytest.mark.parametrize('opacity', [.25, .5])
def test_transparent_surface_keeps_straight_color_and_independent_white_composite(opacity):
    from PIL import Image
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="16">'
           f'<rect x="3" y="2" width="12" height="10" fill="#204080" opacity="{opacity}"/>'
           '</svg>')
    rgba = fonts.render_svg_rgba(svg, 20, 16)
    if rgba is None:
        pytest.skip('Optional installed librsvg/Cairo libraries unavailable')
    assert rgba.shape == (16, 20, 4) and rgba.dtype == np.uint8
    assert rgba[0, 0, 3] == 0
    assert abs(int(rgba[5, 5, 3])-round(opacity*255)) <= 1
    np.testing.assert_allclose(rgba[5, 5, :3], [32, 64, 128], atol=1)
    background = Image.new('RGBA', (20, 16), 'white')
    background.alpha_composite(Image.fromarray(rgba))
    actual = np.asarray(background.convert('RGB'))[:, :, ::-1]
    np.testing.assert_allclose(actual, render_librsvg(svg, 20, 16), atol=1)


@pytest.mark.parametrize('platform',['nt','posix'])
@pytest.mark.parametrize('family',['Arial','Times New Roman','Courier New'])
def test_requested_installed_font_rendering_is_platform_independent(monkeypatch,platform,family):
    import os
    from types import SimpleNamespace
    import cv2
    import fitz
    from src.iCCModules import imageCompositeConverterRendering as rendering
    if fonts._libraries() is None:
        pytest.skip('Optional installed librsvg/Cairo libraries unavailable')
    monkeypatch.setattr(rendering,'os',SimpleNamespace(name=platform,environ=os.environ))
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30">'
           '<circle cx="15" cy="15" r="13" fill="#eee" stroke="gray"/>'
           f'<text x="15.25" y="22.3" text-anchor="middle" font-family="{family}" '
           'font-weight="700" font-size="17.9" fill="#666">P</text></svg>')
    actual = rendering.render_svg_to_numpy_inprocess(svg,30,30,fitz_module=fitz,
        np_module=np,cv2_module=cv2,prefer_standards=True)
    np.testing.assert_array_equal(actual,render_librsvg(svg,30,30))
