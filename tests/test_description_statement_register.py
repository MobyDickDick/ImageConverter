import json

import pytest

from src.imageConverterDescriptionContract import description_contract, independent_inventory, cli_description_contract


CIRCLE = '<svg width="40" height="40"><circle cx="20" cy="20" r="10"/></svg>'
SQUARE = '<svg width="40" height="40"><rect x="5" y="5" width="30" height="30"/></svg>'
DIAGONALS = SQUARE.replace('</svg>', '<line x1="5" y1="5" x2="35" y2="35" stroke="black"/><line x1="35" y1="5" x2="5" y2="35" stroke="black"/></svg>')


def test_register_keeps_source_text_objects_and_three_statuses():
    result = description_contract('Ein Kreis.', CIRCLE, source='input.xml')
    assert result['overall_approval']
    row = result['statements'][0]
    assert row['original_text'] == row['text'] == 'Ein Kreis.'
    assert row['source']['document'] == 'input.xml' and row['objects'] == ['circle_0']
    assert (row['understood'], row['implemented'], row['checked']) == ('yes', 'yes', 'passed')


@pytest.mark.parametrize('text', ['Zwei oder drei Kreise.', 'Ein zauberhafter Kreis.', 'Ein Kreis. Ein unbekanntes Bauteil.', 'Zwei Kreise. Die drei Kreise sind grau.'])
def test_ambiguous_or_unknown_statements_block_approval_but_preserve_draft(text):
    result = description_contract(text, CIRCLE)
    assert not result['overall_approval'] and result['draft_preserved']
    assert any(row['checked'] != 'passed' for row in result['statements'])


def test_independent_count_is_not_taken_from_compiler(monkeypatch):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    original = language.description_assertions
    def wrong(text):
        result = original(text)
        result['objects'] = {'circle': 1}
        return result
    monkeypatch.setattr(language, 'description_assertions', wrong)
    result = description_contract('Zwei Kreise.', CIRCLE)
    assert result['independent_inventory'] == [dict(kind='circle', expected=2, observed=1,
        status='violated', method='separate_explicit_text_count_vs_native_svg')]
    assert not result['overall_approval']


def test_missing_diagonal_blocks_approval_without_consulting_pixel_score():
    text = 'Ein Quadrat mit zwei Diagonalen.'
    good = description_contract(text, DIAGONALS)
    bad = description_contract(text, DIAGONALS.replace('<line x1="35" y1="5" x2="5" y2="35" stroke="black"/>', ''))
    assert good['overall_approval'], good
    assert not bad['overall_approval'] and bad['relation_check']['geometry_status'] == 'violated'
    assert {r['kind'] for r in good['search_contract']['relations']} == {'diagonal'}


def test_wrong_triangle_contact_is_not_accepted_as_a_pixel_match():
    text = 'Zwei Dreiecke, welche sich in einem Punkt berühren.'
    svg = '<svg width="40" height="40"><polygon points="20,20 5,10 5,30"/><polygon points="20,20 35,30 35,10"/></svg>'
    good = description_contract(text, svg)
    bad = description_contract(text, svg.replace('20,20 35,30 35,10', '22,20 37,30 37,10'))
    assert good['relation_check']['geometry_status'] == 'passed'
    assert not bad['overall_approval'] and bad['relation_check']['geometry_status'] == 'violated'


def test_form_symmetry_does_not_silently_prove_colour_symmetry():
    form = description_contract('Ein Kreis. Die Form ist vertikal symmetrisch.', CIRCLE)
    colour = description_contract('Ein Kreis. Die Farbe ist vertikal symmetrisch.', CIRCLE)
    assert form['overall_approval'], form
    assert form['statements'][1]['relations'][0]['kind'] == 'form_symmetry'
    assert not colour['overall_approval'] and colour['statements'][1]['checked'] == 'open'


def test_reference_derivation_and_pixel_colour_are_explicit():
    import numpy as np
    image = np.full((40, 40, 3), 255, dtype='uint8')
    image[10:30, 10:30] = [20, 70, 140]
    refs = [dict(key='donor', original_description='Ein Kreis.', description='Ein Kreis.')]
    result = description_contract('Ein Kreis.', CIRCLE, original_text='Form wie donor.', references=refs, image=image)
    assert result['original_text'] == 'Form wie donor.' and result['references'] == refs
    assert result['statements'][0]['original_text'] is None
    assert result['statements'][0]['derivation'] == 'resolved_from_explicit_references'
    assert result['inferred_paint']['rgb'] == [20, 70, 140]
    assert result['inferred_paint']['source'] == 'input_pixels'


def test_cli_uses_only_supplied_description_table_and_keeps_open_svg(tmp_path):
    table = tmp_path/'input.csv'
    table.write_text('Wurzelform,Beschreibung\nneutral,Ein zauberhafter Kreis.\n', encoding='utf-8')
    svg = tmp_path/'neutral.svg'; svg.write_text(CIRCLE)
    row = dict(search_satisfactory=True, status='validated')
    result = cli_description_contract(row, filename='neutral.png', descriptions_path=str(table),
        svg_path=str(svg), image=None, base_name_fn=lambda value: value)
    assert row['status'] == 'draft' and not row['overall_approval']
    assert svg.read_text() == CIRCLE and result['source'] == str(table)


def test_pixel_passing_export_cannot_approve_an_open_statement(tmp_path, monkeypatch):
    import cv2
    from tools import run_plan_b_variations as gates
    from src.imageConverterQualityStatus import export_evidence
    svg = tmp_path/'result.svg'; svg.write_text(CIRCLE)
    monkeypatch.setattr(cv2, 'imread', lambda _: object())
    monkeypatch.setattr(gates, 'measure_quality', lambda *a, **k: dict(satisfactory=True))
    result = export_evidence(tmp_path/'source.png', svg, 'Ein zauberhafter Kreis.')
    assert result['pixel_status'] == 'passed' and result['status'] == 'draft'
    assert not result['description_contract']['overall_approval']


def test_shared_relation_contract_survives_geometry_mutation_and_ranks_bad_contact_last():
    import numpy as np
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    from src.iCCModules.imageCompositeConverterDescriptionScene import scene_search_program
    from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, geometry
    from src.imageConverterDraftSearch import candidate_rank
    text = 'Ein Quadrat mit zwei Diagonalen.'
    scene = description_assertions(text)['description_scene']
    program = scene_search_program(scene, dict(objects=[dict(id='box',kind='square'),
        dict(id='a',kind='line',role='diagonal'),dict(id='b',kind='line',role='diagonal')],relations=[]))
    values = np.full((3, STRIDE), .5)
    values[0, :5] = [.37,.62,.43,.21,.13]
    shapes = geometry(program, values, 80, 80)
    for relation in program['relations']:
        parent, line = (shapes[key] for key in relation['objects'])
        np.testing.assert_allclose(line['points'], parent['points'][relation['corners']])
    report = description_contract(text, DIAGONALS)
    assert report['search_contract']['source_sha256'] == program['description_scene']['source']['sha256']
    quality = dict(passed=True,normalized_mse=0.,edge_alignment=1.,foreground_iou=1.)
    broken = DIAGONALS.replace('x2="35" y2="35"', 'x2="30" y2="35"')
    assert candidate_rank(DIAGONALS,quality,description_assertions(text)) < candidate_rank(broken,quality,description_assertions(text))


def test_square_handle_and_shared_apex_are_checked_as_one_contact_assignment():
    text = ('Ein Quadrat. Zwei Dreiecke mit gemeinsamer Spitze. '
            'Von der gemeinsamen Spitze führt ein Griff zur rechten Seite des Quadrats.')
    body = ('<rect x="5" y="15" width="10" height="10"/>'
            '<line x1="15" y1="20" x2="25" y2="20" stroke="black"/>'
            '<polygon points="25,20 33,16 33,24"/><polygon points="25,20 17,24 17,16"/>')
    good = description_contract(text, '<svg width="40" height="40">'+body+'</svg>')
    bad = description_contract(text, '<svg width="40" height="40">'+body.replace('x1="15"','x1="14"')+'</svg>')
    assert good['relation_check']['geometry_status'] == 'passed', good
    assert bad['relation_check']['geometry_status'] == 'violated' and not bad['overall_approval']


def test_uncompiled_overlap_is_visible_and_cannot_be_approved():
    result = description_contract('Ein Kreis. Ein Quadrat überdeckt den Kreis.',
                                  CIRCLE.replace('</svg>', '<rect x="10" y="10" width="20" height="20"/></svg>'))
    assert not result['overall_approval']
    assert result['statements'][1]['unsupported_relation']
    assert 'occlusion' in result['search_contract']['uncompiled_relations']


@pytest.mark.parametrize('cycle', [False, True])
def test_xml_reference_resolution_precedes_geometry_and_exposes_cycles(tmp_path, cycle):
    table = tmp_path/'input.xml'
    donor = 'Form wie neutral.' if cycle else 'Ein Kreis.'
    table.write_text('<root><entry key="neutral"><beschreibung>Form wie donor.</beschreibung></entry>'
                     f'<entry key="donor"><beschreibung>{donor}</beschreibung></entry></root>', encoding='utf-8')
    svg = tmp_path/'neutral.svg'; svg.write_text(CIRCLE)
    row = dict(search_satisfactory=True, status='validated')
    result = cli_description_contract(row, filename='neutral.png', descriptions_path=str(table),
        svg_path=str(svg), image=None, base_name_fn=lambda value: value)
    assert result['source'] == str(table) and result['original_text'] == 'Form wie donor.'
    if cycle:
        assert result['resolution_status'] == 'error' and not result['overall_approval']
    else:
        assert result['overall_approval'] and result['references'][0]['key'].casefold() == 'donor'
        assert result['references'][0]['original_description'] == 'Ein Kreis.'


def test_unrecognized_curve_is_unchecked_not_a_proven_missing_object():
    svg = '<svg width="40" height="40"><path d="M 10 20 C 10 5 30 5 30 20 C 30 35 10 35 10 20 Z"/></svg>'
    result = description_contract('Ein Kreis.', svg)
    assert result['independent_inventory'][0]['status'] == 'unchecked'
    assert not result['overall_approval']
