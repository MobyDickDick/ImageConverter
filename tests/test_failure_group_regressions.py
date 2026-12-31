"""Small saved-vector witnesses for the reported failure groups; no search runs."""
import pytest

from src.imageConverterDescriptionContract import description_contract, independent_inventory
from tests.test_colored_symmetric_circle_lines import DESCRIPTION, independent_svg


def test_complete_native_grammar_closes_existing_circle_line_statements():
    result = description_contract(DESCRIPTION, independent_svg('horizontal', 80, '#b62a40'))
    assert result['overall_approval'], result
    assert result['native_contract']['coverage'] == 'complete_text'
    assert result['native_contract']['status'] == 'passed'
    assert all(statement['checked'] == 'passed' for statement in result['statements'])
    assert [(row['kind'], row['expected'], row['observed']) for row in result['independent_inventory']] == [
        ('circle', 1, 1), ('line', 2, 2)]


@pytest.mark.parametrize('extra', [' Ein zauberhaftes Bauteil.', ' Zusätzlich ein Quadrat.', ' Ohne Linien.'])
def test_native_grammar_never_swallows_unhandled_additions(extra):
    result = description_contract(DESCRIPTION+extra, independent_svg('horizontal', 80, '#b62a40'))
    assert not result['overall_approval']
    assert 'native_contract' not in result


@pytest.mark.parametrize('damage', ['missing_line', 'wrong_axis', 'detached', 'wrong_fill'])
def test_closed_native_proof_still_rejects_wrong_geometric_contacts(damage):
    from xml.etree import ElementTree as ET
    root = ET.fromstring(independent_svg('horizontal', 80, '#b62a40'))
    lines = [node for node in root if node.tag.endswith('line')]
    if damage == 'missing_line':
        root.remove(lines[0])
    elif damage == 'wrong_axis':
        root.set('transform', 'rotate(90 40 40)')
    elif damage == 'wrong_fill':
        next(node for node in root if node.tag.endswith('circle')).set('fill', '#295cb6')
    else:
        lines[0].set('x1', str(float(lines[0].get('x1'))+5))
    result = description_contract(DESCRIPTION, ET.tostring(root, encoding='unicode'))
    assert not result['overall_approval']
    assert result['native_contract']['status'] == 'violated'


def test_unspecified_plural_never_becomes_an_independent_count_of_one():
    svg = independent_svg('horizontal', 80, '#b62a40')
    assert independent_inventory('Kreise.', svg) == []


def test_windows_console_encoding_never_loses_unicode_log_or_conversion_result():
    import io
    from src.iCCModules.imageCompositeConverterCli import TeeTextIO
    buffer = io.BytesIO()
    console = io.TextIOWrapper(buffer, encoding='cp1252')
    journal = io.StringIO()
    tee = TeeTextIO(console, journal)
    text = 'verstanden → umgesetzt → geprüft · 中文\n'
    assert tee.write(text) == len(text)
    tee.flush()
    assert journal.getvalue() == text
    assert b'\\u2192' in buffer.getvalue() and b'\\u4e2d' in buffer.getvalue()


def test_geometry_only_native_contract_cannot_certify_colour_prose():
    from src.imageConverterDescriptionContract import _closed_native_contract
    from src.iCCModules.imageCompositeConverterSymmetricCircleLines import symmetric_circle_lines_spec
    text = ('Kreis mit grauem Rand und zwei dunkelgrauen Linien, deren Enden den Kreisrand berühren. '
            'Die Linien laufen nach oben aufeinander zu. '
            'Die Form ist symmetrisch in Bezug auf eine vertikale Symmetrieachse.')
    spec = symmetric_circle_lines_spec(text)
    assert spec is not None and 'paint_contract' not in spec
    assert _closed_native_contract(text, independent_svg('vertical', 80, '#b62a40')) is None
