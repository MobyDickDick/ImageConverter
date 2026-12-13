import hashlib

import pytest

from src.iCCModules.imageCompositeConverterSimilarity import (
    SimilarityReferenceError, resolve_similarity_description as resolve,
)


def test_multilevel_full_alias_keeps_topology_and_variant_label():
    result = resolve('Wie MID, ohne Text.', {
        'MID': 'Wie BASE.',
        'BASE': 'Ein grauer Kreis. Zwei Linien berühren den Kreis. Text "M".',
    })
    assert 'Zwei Linien berühren den Kreis' in result.text
    assert '"M"' not in result.text
    assert {r['key'] for r in result.references} == {'MID', 'BASE'}
    assert all(r['description_sha256'] == hashlib.sha256(r['description'].encode()).hexdigest()
               for r in result.references)


def test_exact_variant_and_literal_reference_label_survive():
    result = resolve('Wie BASE_L.', {
        'BASE_L': 'Ein roter Kreis. Text "Wie UNKNOWN,.;  M".',
        'BASE': 'Ein blaues Quadrat.',
    })
    assert 'roter Kreis' in result.text
    assert '"Wie UNKNOWN,.;  M"' in result.text
    assert 'Quadrat' not in result.text


@pytest.mark.parametrize('text,catalog,message', [
    ('Wie A.', {'A': 'Wie B.', 'B': 'Wie A.'}, 'Zyklische'),
    ('Wie MISSING.', {}, 'MISSING'),
    ('Unzugeordnete Wurzelform. Kreis als Geometrie-Hinweis.', {}, 'Platzhalter'),
    ('Wie A.', {'A': 'Unzugeordnete Wurzelform'}, 'Platzhalter'),
    ('Wie A, 90° nach rechts gedreht.', {'A': 'Ein Kreis mit Griff.'}, 'Variantenänderung'),
])
def test_open_source_cannot_become_a_complete_description(text, catalog, message):
    with pytest.raises(SimilarityReferenceError, match=message):
        resolve(text, catalog)


def test_full_alias_color_override_and_label_are_preserved():
    result = resolve('Wie A, jedoch rot. Text "R".', {'A': 'Ein blauer Kreis. Text "B".'})
    assert 'roter Kreis' in result.text
    assert '"R"' in result.text and '"B"' not in result.text
