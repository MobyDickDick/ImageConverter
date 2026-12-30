"""Composite symbol bars must not become additional scene line obligations."""
from pathlib import Path

import pytest

from src.imageConverterSample import prepare_sample, repair_sample_contract
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import mentions, mask_symbol_construction_lines
from src.iCCModules.imageCompositeConverterRepresentation import validate_object_limits


DESCRIPTION = ('Stehendes Rechteck mit grauem Rand, dunkelgraue Diagonale von oben rechts '
               'nach unten links, "+" oben links. Das "+"-Zeichen besteht aus zwei '
               'senkrecht abgeschnittenen Linien. Der graue Rand wird dupliziert. '
               'Die Diagonale wird unter den grauen Rand gezogen und am Rand abgeschnitten.')
FIXTURE = Path(__file__).parent / 'fixtures/symbol_construction/template.svg'


def test_reported_template_survives_symbol_construction_contract():
    assertions = description_assertions(DESCRIPTION)
    assert assertions['symbol_strokes'] == 2
    assert assertions['objects'] == dict(rect=1, diagonal=1)
    svg = prepare_sample(FIXTURE.read_bytes(), 40, 80)
    validate_object_limits(svg, assertions['objects'], complete=True, symbol_strokes=2)
    assert repair_sample_contract(svg, DESCRIPTION, 40, 80) == svg


@pytest.mark.parametrize('clause', [
    'Das "+"-Zeichen besteht aus zwei senkrecht abgeschnittenen Linien.',
    'Das „+“-Zeichen besteht aus 2 grauen Strichen.',
    'Ein Pluszeichen, bestehend aus zwei Linien.',
    'Das Minuszeichen besteht aus einer horizontalen Linie.',
    'Das "−"-Zeichen wird aus einem grauen Strich gezeichnet.',
])
def test_symbol_bars_do_not_hide_independent_lines_or_change_offsets(clause):
    text = 'Ein Rechteck. '+clause+' Zwei zusätzliche Linien rechts.'
    assert description_assertions(text)['objects'] == dict(rect=1, line=2)
    lines = [m for m in mentions(text) if m['kind'] == 'line']
    assert len(lines) == 1 and lines[0]['count'] == 2
    evidence = lines[0]['evidence']
    assert text[evidence['start']:evidence['end']] == evidence['text']
    assert len(mask_symbol_construction_lines(text)) == len(text)


def test_independent_line_is_still_required_beside_plus():
    assertions = description_assertions(DESCRIPTION+' Eine zusätzliche Linie rechts.')
    assert assertions['objects']['line'] == 1
    svg = prepare_sample(FIXTURE.read_bytes(), 40, 80)
    with pytest.raises(ValueError, match='logical_object_count:line:1:0'):
        validate_object_limits(svg, assertions['objects'], complete=True, symbol_strokes=2)


@pytest.mark.parametrize('clause', [
    'Das "+"-Zeichen besteht aus zwei grauen Linien.',
    'Das Minuszeichen besteht aus einer horizontalen Linie.',
])
def test_symbol_construction_preserves_later_references_and_text_evidence(clause):
    text = 'Ein Rechteck. '+clause+'\nZwei zusätzliche Linien rechts. Die beiden Linien sind schwarz.'
    assert description_assertions(text)['objects'] == dict(rect=1, line=2)
    lines = [item for item in mentions(text) if item['kind'] == 'line']
    assert len(lines) == 2 and not lines[0]['reference'] and lines[1]['reference']
    for item in lines:
        evidence = item['evidence']
        assert text[evidence['start']:evidence['end']] == evidence['text']


@pytest.mark.parametrize('text', [
    'Ein Kreis besteht aus zwei Linien.',
    'Ein Pluszeichen. Zwei Linien rechts.',
    'Das Pluszeichen besteht aus drei Linien.',
    'Das Minuszeichen besteht aus zwei Linien.',
    'Das Pluszeichen besteht aus zwei Kreisen und drei Linien.',
    'Das Pluszeichen besteht aus zwei Linienzügen und einer Linie.',
])
def test_only_explicit_supported_symbol_construction_is_masked(text):
    assert mask_symbol_construction_lines(text) == text
