"""Phase-0 regressions; render dispatch uses doubles, never native renderers."""
import pytest

from src.iCCModules import imageCompositeConverterRenderDispatch as dispatch
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    DescriptionRejected, description_assertions, validate_svg_assertions,
)


@pytest.mark.parametrize('explicit', [False, True])
@pytest.mark.parametrize('available', [False, True])
def test_cli_label_uses_isolated_renderer_before_any_fallback(monkeypatch, explicit, available):
    monkeypatch.setattr(dispatch, '_RENDER_CACHE', dispatch.OrderedDict())
    calls = []
    marker = object() if available else None

    def isolated(*args, **kwargs):
        calls.append('isolated')
        return marker

    def inprocess(*args, **kwargs):
        pytest.fail('CLI label bypassed renderer isolation')

    result = dispatch.renderSvgToNumpyImpl(
        '<svg width="40" height="40"><text x="2" y="20">VOC</text></svg>',40,40,
        svg_render_subprocess_enabled=True,under_pytest_runtime=False,
        svg_render_subprocess_explicit=explicit,
        is_fitz_open_monkeypatched_fn=lambda:False,
        render_svg_to_numpy_via_subprocess_fn=isolated,
        is_inprocess_renderer_monkeypatched_fn=lambda:False,
        render_svg_to_numpy_inprocess_fn=inprocess)
    assert result is marker
    assert calls == ['isolated']


@pytest.mark.parametrize('stroke', ['', 'stroke="none"', 'stroke="black"'])
def test_plus_inventory_distinguishes_nonpainting_remnant_from_visible_extra_line(stroke):
    assertions = description_assertions('Ein Rechteck mit einer Diagonale und einem Pluszeichen.')
    svg = ('<svg width="80" height="80"><rect x="2" y="2" width="76" height="76"/>'
           '<line x1="2" y1="78" x2="78" y2="2"/>'
           '<path d="M 8 12 H 18 M 13 7 V 17" fill="none" stroke="black"/>'
           f'<path d="M 8 25 H 18" fill="none" {stroke}/></svg>')
    if stroke == 'stroke="black"':
        with pytest.raises(DescriptionRejected):
            validate_svg_assertions(svg, assertions)
    else:
        validate_svg_assertions(svg, assertions)
