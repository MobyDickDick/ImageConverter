"""Editor centreline remnants must not discard the selected green template."""
from pathlib import Path

import pytest

from src.imageConverterSample import prepare_sample, repair_sample_contract
from src.iCCModules.imageCompositeConverterRepresentation import logical_inventory, validate_object_limits


FIXTURE = Path(__file__).parent/'fixtures/template_diagonal_inventory/template.svg'
LIMITS = dict(rect=1, diagonal=1, circle=1)
DESCRIPTION = ('Rechteck hochkant, graue Umrandung. '
               'Farbverlauf Füllung des Rechtecks: Dunkelgrün, hellgrün, dunkelgrün. '
               'Graue Diagonale von unten links nach oben Rechts. '
               'Die Diagonale wird als Polygon gezeichnet und oben und und unten horizontal abgeschnitten. '
               'In der Mitte ein dunkelgrauer Punkt.')


def test_editor_template_has_one_painted_diagonal_after_resizing():
    svg = prepare_sample(FIXTURE.read_bytes(), 30, 60)
    assert logical_inventory(svg, LIMITS) == LIMITS
    validate_object_limits(svg, LIMITS, complete=True)


def test_green_editor_template_is_retained_by_contract_repair():
    svg = prepare_sample(FIXTURE.read_bytes(), 30, 60)
    # Retention must preserve all original gradients, IDs and local geometry.
    assert repair_sample_contract(svg, DESCRIPTION, 30, 60) == svg


@pytest.mark.parametrize('paint', [
    '',
    'stroke="none"',
    'style="stroke:none"',
])
def test_unstroked_two_point_path_adds_no_diagonal(paint):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="30" height="60">'
           f'<path d="M 2 2 L 28 58" {paint}/></svg>')
    assert logical_inventory(svg, dict(diagonal=0)) == dict(diagonal=0)


@pytest.mark.parametrize('content', [
    '<path d="M 2 2 L 28 58" stroke="gray"/>',
    '<g stroke="gray"><g><path d="M 2 2 L 28 58"/></g></g>',
    '<style>.visible {stroke:gray}</style><path class="visible" d="M 2 2 L 28 58"/>',
    '<path d="M 2 2 L 28 58 L 10 50" fill="gray"/>',
])
def test_visible_extra_path_still_fails_closed_inventory(content):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="60">{content}</svg>'
    with pytest.raises(ValueError, match='logical_object_count:diagonal'):
        validate_object_limits(svg, dict(diagonal=0), complete=True)
