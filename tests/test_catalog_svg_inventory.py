"""KATALOG-03 controls, prepared for the manual runner only."""
from xml.etree import ElementTree as ET

import pytest

from src.iCCModules.imageCompositeConverterGeometryIr import (
    buildGeometryIrFromDescriptionImpl, renderGeometryIrToSvgImpl,
)
from src.iCCModules.imageCompositeConverterRepresentation import (
    logical_inventory, validate_object_limits,
)


@pytest.mark.parametrize('width,height', [(30, 30), (40, 80), (80, 40)])
@pytest.mark.parametrize('description', [
    'Ein grau umrandetes Quadrat. Horizontaler Farbverlauf.',
    'Ein Quadrat.',
])
def test_named_square_seed_has_equal_displayed_sides(width, height, description):
    elements = buildGeometryIrFromDescriptionImpl(description)
    # Independent mutations of normalized bounds must retain the named form.
    for element in elements:
        if element.get('shape') == 'square':
            element['bbox'] = [.13, .17, .61, .43]
    svg = renderGeometryIrToSvgImpl(width, height, elements)
    rectangles = [node for node in ET.fromstring(svg).iter()
                  if node.tag.rsplit('}', 1)[-1] == 'rect']
    assert rectangles
    for node in rectangles:
        assert float(node.get('width')) == pytest.approx(float(node.get('height')))
    assert logical_inventory(svg, {'square': 1}) == {'square': 1}


def test_mixed_or_negated_square_does_not_constrain_rectangular_parent():
    for description in ('Ein Rechteck und ein Quadrat.', 'Ein Rechteck ohne Quadrat.'):
        elements = buildGeometryIrFromDescriptionImpl(description)
        assert not any(element.get('shape') == 'square' for element in elements)


@pytest.mark.parametrize('body', [
    '<rect x="10" y="10" width="20" height="20"/>',
    '<path d="M10 10 H30 V30 H10 Z"/>',
])
def test_square_inventory_equivalence_preserves_transforms_and_extra_objects(body):
    def svg(content):
        return '<svg width="80" height="80" viewBox="0 0 80 80">' + content + '</svg>'
    transformed = '<g transform="translate(7 9) rotate(23) scale(1.2)">' + body + '</g>'
    validate_object_limits(svg(transformed), {'square': 1}, complete=True)
    with pytest.raises(ValueError, match='logical_object_count:square:1:2'):
        validate_object_limits(svg(transformed + transformed), {'square': 1}, complete=True)
    with pytest.raises(ValueError, match='logical_object_count:square:1:0'):
        validate_object_limits(svg(''), {'square': 1}, complete=True)


def test_four_unconnected_strokes_and_unknown_curves_are_not_certified_squares():
    for body in (
        '<line x1="10" y1="10" x2="30" y2="10"/>'
        '<line x1="30" y1="10" x2="30" y2="30"/>'
        '<line x1="30" y1="30" x2="10" y2="30"/>'
        '<line x1="10" y1="30" x2="10" y2="10"/>',
        '<path d="M10 10 Q30 10 30 30 Z"/>',
    ):
        with pytest.raises(ValueError, match='logical_object_count:square:1:0'):
            validate_object_limits('<svg width="80" height="80">' + body + '</svg>',
                                   {'square': 1}, complete=True)


def test_native_circle_inventory_keeps_displayed_shape_and_duplicates():
    svg = ('<svg width="80" height="80"><g transform="translate(8 9) rotate(35) scale(1.2)">'
           '<circle cx="20" cy="20" r="10"/></g></svg>')
    validate_object_limits(svg, {'circle': 1}, complete=True)
    with pytest.raises(ValueError, match='logical_object_count:circle:1:0'):
        validate_object_limits(svg.replace('scale(1.2)', 'scale(1.2 .7)'),
                               {'circle': 1}, complete=True)
