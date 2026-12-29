"""Regression witnesses for axis wording and interrupted progress publication."""
from pathlib import Path

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, validate_search_inventory,
)
from src.iCCModules.imageCompositeConverterDescriptionScene import mentions


DESCRIPTION = (
    'Pumpensymbol grau: grauer Kreis, hellgrauer Hintergund. '
    'Im Kreis ist ein dunkelgraues dreieck, Symmetrisch zu senkrechter Linie, '
    'nicht ganz gleichseitig (waagerechte Line unten ist ein weig kürzer)'
)
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
       '<circle cx="20" cy="20" r="19" fill="#e6e6e6" '
       'stroke="#818282" stroke-width="1.5"/>'
       '<polygon points="5.25,31 20.25,1.25 34.75,31" fill="#808080"/></svg>')


@pytest.mark.parametrize('axis', ['senkrechter Linie', 'einer senkrechten Linie',
                                'der vertikalen Linie', 'waagerechter Linie'])
def test_symmetry_reference_without_article_keeps_the_pump_start(axis):
    text = DESCRIPTION.replace('senkrechter Linie', axis)
    assertions = description_assertions(text)
    assert assertions['objects'] == {'circle': 1, 'triangle': 1}
    assert not any(item['kind'] == 'line' for item in mentions(text))
    validate_search_inventory(SVG, assertions)


def test_axis_mask_preserves_an_independently_declared_painted_line():
    text = DESCRIPTION + '. Eine schwarze senkrechte Linie rechts neben dem Kreis.'
    assert description_assertions(text)['objects']['line'] == 1
    lines = [item for item in mentions(text) if item['kind'] == 'line']
    assert len(lines) == 1
    evidence = lines[0]['evidence']
    assert text[evidence['start']:evidence['end']] == evidence['text']
    assert 'schwarze' in evidence['text']


def test_passing_pump_start_outranks_a_poor_draft_with_unresolved_symmetry():
    from src.imageConverterDraftSearch import candidate_rank
    assertions = description_assertions(DESCRIPTION)
    good = dict(passed=True, normalized_mse=.001, edge_alignment=.99,
                foreground_iou=.99, regional_geometry=dict(passed=True))
    poor = dict(passed=False, normalized_mse=.043, edge_alignment=.595,
                foreground_iou=.739, regional_geometry=dict(passed=True))
    # An unresolved semantic claim must stay visible without displacing the
    # better image by a draft that cannot certify that same claim either.
    good_rank = candidate_rank(SVG, good, assertions)
    poor_rank = candidate_rank(SVG, poor, assertions)
    assert good_rank[1] and poor_rank[1]
    assert good_rank < poor_rank


def test_progress_publication_retries_a_windows_reader_lock(tmp_path, monkeypatch):
    from src import imageConverterPreview as preview
    destination = tmp_path/'geometric-draft.json'
    destination.write_text('{"result": false}', encoding='utf-8')
    original_replace = Path.replace
    attempts = []

    def locked_once(path, target):
        attempts.append(path)
        if len(attempts) == 1:
            raise PermissionError('reader holds destination')
        return original_replace(path, target)

    monkeypatch.setattr(Path, 'replace', locked_once)
    monkeypatch.setattr(preview.time, 'sleep', lambda seconds: None)
    preview.atomic_text(destination, '{"result": true}')
    assert len(attempts) == 2
    assert destination.read_text(encoding='utf-8') == '{"result": true}'
    assert not destination.with_suffix('.json.tmp').exists()
