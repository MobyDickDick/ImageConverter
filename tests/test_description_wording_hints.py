import numpy as np

from src.imageConverterDescriptionCheck import check_description, wording_hints


def test_supported_misspelling_is_returned_with_original_text_and_location():
    text='Zwei gleichschnkliche Dreiecke.'
    hints=wording_hints(text)
    assert len(hints)==1
    hint=hints[0]
    assert hint['suggestion']=='gleichschenklige'
    assert text[hint['start']:hint['end']]=='gleichschnkliche'


def test_correct_word_and_quoted_labels_do_not_get_spelling_hints():
    assert wording_hints('Gleichschenklige Dreiecke mit Beschriftung "gleichschnkliche".')==[]
    assert wording_hints('Beschriftung „gleichschnkliche“ und »gleichschnkliche«.')==[]


def test_wording_hint_survives_unknown_raster_check_without_rewriting_input(monkeypatch):
    from src import imageConverterDescriptionCheck as module
    monkeypatch.setattr(module,'plain_shape',lambda image:None)
    monkeypatch.setattr(module,'_primary_outline',lambda image:None)
    text='Zwei gleichschnkliche Dreiecke.'
    report=check_description(np.full((10,10,3),255,dtype=np.uint8),text)
    assert report['status']=='unknown'
    assert report['description']==text
    assert report['wording_hints'][0]['suggestion']=='gleichschenklige'
