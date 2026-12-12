from __future__ import annotations

from pathlib import Path

import src.imageCompositeConverter as converter
from src.iCCModules import imageCompositeConverterGradientStripeStrategy as helpers

np = converter._importWithVendoredFallback("numpy")


def test_detect_gradient_stripe_strategy_is_disabled() -> None:
    img = np.full((20, 120, 3), 255, dtype=np.uint8)
    for x in range(10, 111):
        t = (x - 10) / 100.0
        # BGR layout
        img[4:9, x] = np.array(
            [
                int(230 - 55 * t),
                int(170 + 20 * t),
                int(160 + 35 * t),
            ],
            dtype=np.uint8,
        )

    strategy = helpers.detectGradientStripeStrategyImpl(img, np_module=np)

    assert strategy is None


def test_build_gradient_stripe_svg_returns_smooth_gradient_panel() -> None:
    strategy = {
        "bbox": {"x": 1.0, "y": 2.0, "width": 30.0, "height": 4.0},
        "vertical": False,
        "stops": [
            {"offset": 0.0, "color": "#112233"},
            {"offset": 0.4, "color": "#445566"},
            {"offset": 1.0, "color": "#778899"},
        ],
    }

    svg = helpers.buildGradientStripeSvgImpl(40, 10, strategy)

    assert 'linearGradient id="smoothPanelGradient"' in svg
    assert 'offset="0%" stop-color="#112233"' in svg
    assert 'offset="100%" stop-color="#778899"' in svg
    assert 'detectedStripeGradient' not in svg
    assert 'rect x="0" y="0" width="40" height="10"' in svg


def test_detect_gradient_stripe_strategy_skips_tiny_canvas_height() -> None:
    img = np.full((6, 80, 3), 255, dtype=np.uint8)
    for x in range(8, 72):
        img[2:4, x] = np.array([170, 180, 190], dtype=np.uint8)

    strategy = helpers.detectGradientStripeStrategyImpl(img, np_module=np)

    assert strategy is None


def test_detect_gradient_strategy_ignores_full_height_vertical_panel() -> None:
    img = np.full((30, 60, 3), 255, dtype=np.uint8)
    for y in range(30):
        if y <= 8:
            t = y / 8.0
            value = int(round(180 + (251 - 180) * t))
        elif y <= 11:
            value = 251
        else:
            t = (y - 11) / 18.0
            value = int(round(251 + (180 - 251) * t))
        img[y, :] = np.array([value, value, value], dtype=np.uint8)
    img[0, :] = np.array([173, 173, 173], dtype=np.uint8)
    img[-1, :] = np.array([173, 173, 173], dtype=np.uint8)
    img[:, 0] = np.array([173, 173, 173], dtype=np.uint8)
    img[:, -1] = np.array([173, 173, 173], dtype=np.uint8)

    strategy = helpers.detectGradientStripeStrategyImpl(img, np_module=np)

    assert strategy is None


def test_ac0vr2_ab_m_sample_uses_smooth_gradients_not_stripe_columns() -> None:
    sample_path = Path("tests/fixtures/plan_b_templates/AC0VR2_AB_M.svg")
    snapshot_path = Path("artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0VR2_AB_M.svg")
    svg = sample_path.read_text(encoding="utf-8")

    assert snapshot_path.read_text(encoding="utf-8") == svg
    assert svg.count("<linearGradient") == 2
    assert svg.count("<rect") == 3
    assert svg.count("<path") == 4
    assert 'width="0.981"' not in svg
    assert 'fill="url(#verticalGrey)"' in svg
    assert 'fill="url(#horizontalSheen)"' in svg


def test_ac0vr2_zl_m_result_is_a_vertical_gradient_not_columns() -> None:
    sample_path = Path("tests/fixtures/plan_b_templates/AC0VR2_ZL_M.svg")
    result_path = Path("artifacts/converted_images/converted_svgs/AC0VR2_ZL_M.svg")
    snapshot_path = Path("artifacts/converted_images/reports/conversion_bestlist_snapshots/AC0VR2_ZL_M.svg")
    svg = result_path.read_text(encoding="utf-8")

    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterCanvas import within_canvas
    # Editor metadata and registered placement can differ. Preserve the
    # historical gradient's actual paint contract rather than XML bytes.
    sample = ET.fromstring(sample_path.read_text(encoding="utf-8"))
    snapshot = ET.fromstring(snapshot_path.read_text(encoding="utf-8"))
    def paint(root):
        gradients = root.findall('.//{*}linearGradient')
        assert len(gradients) == 1
        gradient = gradients[0]
        assert float(gradient.get('x1')) == float(gradient.get('x2'))
        assert float(gradient.get('y1')) < float(gradient.get('y2'))
        return [dict(stop.attrib) for stop in gradient.findall('{*}stop')]
    assert paint(snapshot) == paint(sample)
    root = ET.fromstring(svg)
    gradients = root.findall('.//{*}linearGradient')
    assert len(gradients) == 1
    gradient = gradients[0]
    assert float(gradient.get('x1')) == float(gradient.get('x2'))
    assert 0 <= float(gradient.get('y1')) < float(gradient.get('y2')) <= 30
    rectangles = root.findall('.//{*}rect')
    assert len(rectangles) == 1
    assert rectangles[0].get('fill') == 'url(#'+gradient.get('id')+')'
    assert within_canvas(svg, 60, 30)
    assert 'width="0.981"' not in svg
