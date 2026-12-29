"""Language polarity and assertions must survive dispatch and early checkpoints."""
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    DescriptionRejected, description_assertions, normalize_description, validate_svg_assertions,
    gradient_direction,
)


def test_misspelled_background_preserves_triangle_fill_negation_and_quoted_label():
    text = 'Ein Dreieck ohne Hintegrund. Beschriftung "Hintegrund".'
    normalized = normalize_description(text)
    assert normalized == 'Ein Dreieck ohne Füllung. Beschriftung "Hintegrund".'
    assert normalize_description(normalized) == normalized


@pytest.mark.parametrize('text', ['Ohne Beschriftung.', 'Schriftzeichen fehlen.', 'Kein Text.'])
def test_absence_is_canonical_without_turning_into_present_label(text):
    assert normalize_description(text).casefold() == 'keine schriftzeichen.'
    assert description_assertions(text)['no_text']


def test_quoted_labels_are_never_normalized():
    text='Die Aufschrift "Umriss horizontal rF" steht in einer runden Scheibe.'
    normalized=normalize_description(text, orientations=True)
    assert '"Umriss horizontal rF"' in normalized
    assert 'Kreisscheibe' in normalized and 'Beschriftung' in normalized
    assert normalize_description(normalized, orientations=True)==normalized


def test_quoted_interior_writing_is_a_required_case_sensitive_label():
    description = 'Eine Kreisscheibe. Im Inneren steht mittig "VOC" in fetter serifenloser Schrift.'
    assertions = description_assertions(description)
    assert assertions['labels']==['VOC']
    assert assertions['objects']==dict(circle=1,text=1)
    svg = '<svg xmlns="http://www.w3.org/2000/svg"><circle cx="20" cy="20" r="15"/><text x="20" y="25">VOC</text></svg>'
    validate_svg_assertions(svg,assertions)
    with pytest.raises(DescriptionRejected,match='wrong_described_labels'):
        validate_svg_assertions(svg.replace('>VOC<','>Voc<'),assertions)


def test_common_minus_and_axis_spellings_preserve_labels_and_negation():
    text = ('Kein Minnus-Zeichen. Ein horizonaler Farbverlauf neben der vertialen Linie. '
            'Die Beschriftung lautet "Minnus horizonaler vertialen".')
    normalized = normalize_description(text)
    assert normalized.startswith('Kein Minus-Zeichen. Ein horizontaler Farbverlauf neben der vertikalen Linie.')
    assert '"Minnus horizonaler vertialen"' in normalized
    assert normalize_description(normalized) == normalized


def test_workbench_minus_typo_preserves_negation_and_quoted_labels():
    text = 'Kein Minzuszeichen. Die Beschriftung lautet "Minzuszeichen".'
    assert normalize_description(text) == 'Kein Minuszeichen. Die Beschriftung lautet "Minzuszeichen".'


def test_waagrecht_variant_preserves_endings_and_quoted_labels():
    text = 'Eine blaue waagrechte Linie, ein waagrechter Verlauf. Beschriftung "waagrecht".'
    assert normalize_description(text) == ('Eine blaue waagerechte Linie, ein waagerechter Verlauf. '
                                           'Beschriftung "waagrecht".')
    assertions = description_assertions('Zwei vertikale Striche rot blau, unten Dreiecke. '
                                        'Links Spitze nach unten, rechts Spitze nach oben. '
                                        'Eine blaue waagrechte Linie.')
    assert assertions['horizontal_bar'] == 'blue'


def test_head_direction_typos_preserve_quoted_labels_and_polarity():
    text = 'Links Spitze nach obben, rechts Spitze nach untten. Beschriftung "Spitze nach untten".'
    normalized = normalize_description(text)
    assert normalized == 'Links Spitze nach oben, rechts Spitze nach unten. Beschriftung "Spitze nach untten".'
    assert normalize_description(normalized) == normalized


def test_triangle_subject_directions_preserve_quotes_and_negation():
    text = ('Das linke Dreiek zeigt nach oben. Das rechte Dreick zeigt nach unten. '
            'Das Dreieck zeigt nicht nach oben. Beschriftung "Dreiek zeigt nach unten".')
    normalized = normalize_description(text)
    assert normalized == ('Das linke Dreieck mit Spitze nach oben. '
                          'Das rechte Dreieck mit Spitze nach unten. '
                          'Das Dreieck zeigt nicht nach oben. Beschriftung "Dreiek zeigt nach unten".')
    assert normalize_description(normalized) == normalized


def test_arrow_subject_and_plural_typo_preserve_quotes_and_negation():
    text = ('Zwei Dreicke. Der linke Pfeil zeigt nach oben, der rechte Pfeil nach unten. '
            'Der Pfeil zeigt nicht nach unten. Beschriftung "Dreicke Pfeil nach unten".')
    normalized = normalize_description(text)
    assert 'Zwei Dreiecke. Der linke Pfeil mit Spitze nach oben, der rechte Pfeil mit Spitze nach unten.' in normalized
    assert 'Der Pfeil zeigt nicht nach unten.' in normalized
    assert '"Dreicke Pfeil nach unten"' in normalized
    assert normalize_description(normalized) == normalized


@pytest.mark.parametrize('fault', ['deformed', 'wrong_direction', 'same_position', 'reflected'])
def test_described_heads_require_shape_separation_and_displayed_direction(fault):
    assertions = description_assertions('Zwei vertikale Linien, rot blau, Dreiecke. '
                                        'Links Spitze nach oben, rechts Spitze nach unten.')
    left = '<polygon points="2,0 0,4 4,4"/>'
    right = '<polygon points="20,0 24,0 22,4"/>'
    if fault == 'deformed':
        right = '<polygon points="20,0 24,40 22,4"/>'
    elif fault == 'wrong_direction':
        right = '<polygon points="22,0 20,4 24,4"/>'
    elif fault == 'same_position':
        right = left
    else:
        right = '<g transform="matrix(1,0,0,-1,0,4)">'+right+'</g>'
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions('<svg>'+left+right+'</svg>', assertions)


def test_nested_reflected_sample_heads_are_checked_after_their_transforms():
    assertions = description_assertions('Zwei vertikale Linien, rot blau, Dreiecke. '
                                        'Links Spitze nach oben, rechts Spitze nach unten.')
    # This probe intentionally supplies only heads; complete object inventories
    # are covered by the complete-scene and fragmentation regressions.
    assertions.pop('objects', None)
    assertions['objects_partial'] = True
    svg = ('<svg><g transform="translate(1 2) scale(2)">'
           '<g transform="matrix(-1,0,0,-1,4,4)"><polygon points="0,0 4,0 2,4"/></g>'
           '<polygon points="20,0 24,0 22,4"/></g></svg>')
    validate_svg_assertions(svg, assertions)


def test_removing_legacy_inventory_does_not_disable_the_complete_scene_contract():
    assertions = description_assertions('Zwei vertikale Linien, rot blau, Dreiecke. '
                                        'Links Spitze nach oben, rechts Spitze nach unten.')
    assertions.pop('objects', None)
    heads = '<svg><polygon points="2,0 0,4 4,4"/><polygon points="20,0 24,0 22,4"/></svg>'
    with pytest.raises(DescriptionRejected,match='missing_related_objects'):
        validate_svg_assertions(heads,assertions)
    assertions['objects_partial'] = True
    validate_svg_assertions(heads,assertions)


def test_spitz_and_gegen_direction_wording_preserves_quotes_and_negation():
    text = ('Links zeigt mit dem Spitz gegen oben, rechts mit der Spitze gegen unten. '
            'Spitz nicht nach unten. Beschriftung "Spitz gegen oben".')
    normalized = normalize_description(text)
    assert normalized == ('Links zeigt mit dem Spitze nach oben, rechts mit der Spitze nach unten. '
                          'Spitz nicht nach unten. Beschriftung "Spitz gegen oben".')
    assert normalize_description(normalized) == normalized


@pytest.mark.parametrize('phrase', ['blaue horizontale', 'horizontale blaue',
                                   'blaue waagerechte', 'waagerechte blaue',
                                   'blauer horizontaler', 'horizontaler blauer',
                                   'blauen horizontalen', 'horizontalen blauen'])
def test_blue_horizontal_bar_color_is_checked_in_both_word_orders(phrase):
    description = ('Zwei vertikale Linien, rot und blau, zwei Dreiecke. '
                   'Links Spitz gegen oben, rechts Spitz nach unten. '+phrase+' Linie.')
    assertions = description_assertions(description)
    assertions.pop('objects', None)  # head/bar unit probe omits the two shafts
    assertions['objects_partial'] = True
    heads = '<polygon points="2,0 0,4 4,4"/><polygon points="20,0 24,0 22,4"/>'
    bar = '<rect x="4" y="68" width="26" height="1" fill="blue"/>'
    validate_svg_assertions('<svg>'+heads+bar+'</svg>', assertions)
    with pytest.raises(DescriptionRejected, match='missing_described_horizontal_bar'):
        validate_svg_assertions('<svg>'+heads+bar.replace('blue', 'red')+'</svg>', assertions)


def test_bar_color_quotes_are_ignored_and_conflicts_rejected():
    description = ('Zwei vertikale Linien, rot und blau, zwei Dreiecke. '
                   'Links Spitze nach oben, rechts Spitze nach unten. Blaue horizontale Linie.')
    assert description_assertions(description+' Beschriftung "horizontale rote Linie".')['horizontal_bar'] == 'blue'
    with pytest.raises(DescriptionRejected, match='conflicting_horizontal_bar_colors'):
        description_assertions(description+' Eine horizontale rote Linie.')


@pytest.mark.parametrize('word', ['Farbübergang', 'Farbenübergang', 'Farbuebergang',
                                 'Graustufenübergang', 'Graustufenuebergang', 'Graustufenverlauf'])
def test_gradient_synonyms_preserve_label_bytes_and_absence(word):
    normalized = normalize_description(f'Vertikaler {word}. Kein Text. Die Farbe heisst "{word}".')
    expected = 'Graustufenverlauf' if word.startswith('Graustufen') else 'Farbverlauf'
    assert normalized.startswith(f'Vertikaler {expected}. keine Schriftzeichen.')
    assert f'"{word}"' in normalized


@pytest.mark.parametrize('text,reason', [
    ('Die Beschriftung lautet "rF". Keine Schriftzeichen.', 'text_present_and_absent'),
    ('Ein Ausrufezeichen. Ohne Beschriftung.', 'text_present_and_absent'),
    ('Die vordere Form liegt links von der hinteren Form.', 'unresolved_depth_selector'),
    ('Es gibt genau zwei Kreise. Das Motiv enthält genau einen Kreis.', 'conflicting_object_counts'),
])
def test_explicit_contradictions_and_unknown_referents_are_rejected(text, reason):
    with pytest.raises(DescriptionRejected,match=reason):
        description_assertions(text)


def test_native_count_excludes_definitions_and_rejects_missing_instances():
    svg='<svg><defs><circle r="3"/></defs><circle r="4"/></svg>'
    validate_svg_assertions(svg,description_assertions('Das Motiv enthält genau einen Kreis.'))
    with pytest.raises(DescriptionRejected,match='object_count'):
        validate_svg_assertions(svg,description_assertions('Das Motiv enthält genau zwei Kreise.'))


@pytest.mark.parametrize('replacement', [
    '<circle cx="5" cy="8" r="3"/>',
    '<ellipse cx="5" cy="8" rx="3" ry="2"/>',
    '<polygon points="0,0 1,1 2,2"/>',
    '<polygon points="0,0 4,0 4,4 0,4"/>',
    '<defs><polygon points="0,0 4,0 2,4"/></defs>',
])
def test_described_arrow_heads_cannot_be_replaced_by_other_primitives(replacement):
    description = ('Zwei vertikale Striche links rot, rechts blau. Unten Dreiecke, '
                   'links Spitze nach oben, rechts Spitze nach untten.')
    assertions = description_assertions(description)
    assertions.pop('objects', None)  # count and direction of heads only
    assertions['objects_partial'] = True
    head = '<polygon points="0,0 4,0 2,4"/>'
    with pytest.raises(DescriptionRejected, match='object_count:triangle:2:1'):
        validate_svg_assertions('<svg>'+head+replacement+'</svg>', assertions)
    validate_svg_assertions('<svg><polygon points="2,0 0,4 4,4" fill="red"/>'
                            '<polygon points="20,0 24,0 22,4" fill="blue"/></svg>', assertions)


def test_triangle_count_is_enforced_before_a_pixel_perfect_checkpoint():
    import numpy as np
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
    from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
    session = ImageSearch(SearchPolicy())
    session.description_assertions = description_assertions('Es gibt genau zwei Dreiecke.')
    image = np.full((10,10,3), 255, dtype=np.uint8)
    session.bind_reference(image)
    with image_search(session), pytest.raises(DescriptionRejected, match='object_count:triangle'):
        validated_result(dict(svg='<svg><polygon points="0,0 4,0 2,4"/><circle r="3"/></svg>',
                              rendered=image), image)
    assert not session.validated


@pytest.mark.parametrize('bar,accepted', [
    ('<line x1="4" y1="68" x2="30" y2="68" stroke="red"/>', True),
    ('<rect x="4" y="68" width="26" height="1" fill="#eb1820"/>', True),
    ('<line x1="4" y1="68" x2="30" y2="69" stroke="red"/>', False),
    ('<line x1="4" y1="68" x2="30" y2="68" stroke="blue"/>', False),
    ('<rect x="4" y="0" width="1" height="102" fill="red"/>', False),
    ('<g transform="rotate(2)"><rect width="26" height="1" fill="red"/></g>', False),
    ('<g transform="translate(1 2) scale(1.1)"><rect width="26" height="1" fill="red"/></g>', True),
])
def test_described_red_horizontal_bar_requires_color_and_exact_direction(bar, accepted):
    assertions = description_assertions('Zwei vertikale Striche rot blau, Dreiecke, '
        'links Spitze nach oben, rechts Spitze nach unten. Unteres Drittel rote horizontale Linie.')
    assertions.pop('objects', None)  # head/bar unit probe omits the two shafts
    assertions['objects_partial'] = True
    heads = '<polygon points="2,0 0,4 4,4"/><polygon points="20,0 24,0 22,4"/>'
    svg = '<svg>'+heads+bar+'</svg>'
    if accepted:
        validate_svg_assertions(svg, assertions)
    else:
        with pytest.raises(DescriptionRejected, match='missing_described_horizontal_bar'):
            validate_svg_assertions(svg, assertions)


def test_quoted_geometry_is_not_an_object_count_assertion():
    assert not description_assertions('Die Aufschrift lautet "Es gibt genau zwei Kreise".')['counts']
    assert description_assertions('Eine Fläche der Farbe "rot". Keine Schriftzeichen.')['no_text']


def test_no_text_contract_is_checked_on_actual_svg():
    with pytest.raises(DescriptionRejected,match='unexpected_text_in_svg'):
        validate_svg_assertions('<svg><text>F</text></svg>',description_assertions('Ein Kreis. Keine Schriftzeichen.'))


def test_count_violation_cannot_be_saved_as_deadline_checkpoint():
    import numpy as np
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch,SearchPolicy,image_search
    from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
    session=ImageSearch(SearchPolicy())
    session.description_assertions=description_assertions('Es gibt genau zwei Kreise.')
    checkpoints=[]
    session.on_validated=lambda *args: checkpoints.append(args)
    image=np.full((10,10,3),255,dtype=np.uint8)
    session.bind_reference(image)
    with image_search(session),pytest.raises(DescriptionRejected,match='object_count'):
        validated_result(dict(svg='<svg><circle r="4"/></svg>',rendered=image),image)
    assert not checkpoints and not session.validated


def test_reflection_retains_original_text_but_normalizes_dispatch_vocabulary():
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    raw='Eine einfarbige runde Scheibe mit dunklem Umriss und serifenloser Aufschrift "rF". Anschlussfrei.'
    text,params=Reflection({'neutral':raw}).parse_description('neutral','neutral.png')
    assert 'kreisscheibe' in text and 'randkontur' in text and 'keine anschlüsse' in text
    assert params['description_fragments'][0]['text']==raw


def test_absence_in_one_image_does_not_leak_into_another_search():
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch,SearchPolicy,image_search
    a,b=ImageSearch(SearchPolicy()),ImageSearch(SearchPolicy())
    a.description_assertions=description_assertions('Keine Schriftzeichen.')
    with image_search(a):
        with image_search(b):
            assert not getattr(b,'description_assertions',None)
    assert a.description_assertions['no_text']


def test_orientation_belongs_to_the_gradient_not_another_bar():
    text=normalize_description('Vertikaler Farbverlauf um eine waagerechte Rechteckfläche.',orientations=True).casefold()
    assert gradient_direction(text,'senkrecht')
    assert not gradient_direction(text,'waagerecht')
    text=normalize_description('Senkrechter Balken im Kreis mit horizontalem Farbverlauf.',orientations=True).casefold()
    assert not gradient_direction(text,'senkrecht')
    assert gradient_direction(text,'waagerecht')
    assert gradient_direction('der farbverlauf der scheibe verläuft waagerecht','waagerecht')


def test_direct_artifact_writer_rejects_counts_before_persisting():
    from types import SimpleNamespace
    from src.iCCModules.imageCompositeConverterIterationInitialization import prepareIterationRuntimeImpl
    saved=[]
    setup=SimpleNamespace(emitIterationDescriptionHeaderImpl=lambda **kw:None,
        ensureIterationOutputDirsImpl=lambda **kw:None,
        buildIterationBaseAndLogPathImpl=lambda **kw:('neutral','unused.log'))
    runtime=SimpleNamespace(buildIterationArtifactCallbacksImpl=lambda **kw:dict(
        write_attempt_artifacts=lambda *args,**kw:saved.append(args)))
    result=prepareIterationRuntimeImpl(filename='neutral.png', params=dict(
        language_assertions=description_assertions('Es gibt genau zwei Kreise.')),
        reports_out_dir=None,svg_out_dir='unused',diff_out_dir='unused',target_img=None,width=10,height=10,
        run_seed=0,pass_seed_offset=0,iteration_setup_helpers=setup,iteration_runtime_helpers=runtime,
        time_ns_fn=lambda:0,render_svg_to_numpy_fn=lambda *args:None,
        create_diff_image_fn=None,cv2_module=None)
    writer=result['artifact_callbacks']['write_attempt_artifacts']
    for failed in (False, True):
        with pytest.raises(DescriptionRejected):
            writer('<svg><circle r="2"/></svg>', failed=failed)
    assert not saved
    writer('<svg><circle r="2"/><circle r="3"/></svg>')
    assert len(saved)==1


def test_reference_inheritance_retains_the_callers_explicit_counts():
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    reflection=Reflection({'neutral':'Wie ZZ1234. Es gibt genau zwei Kreise.'})
    reflection._inherit_mode_from_reference=lambda **kw:('reference',dict(mode='non_composite',elements=[],
        language_assertions=dict(counts=[],no_text=True)))
    _,params=reflection.parse_description('neutral','neutral.png')
    assertions = params['language_assertions']
    assert {k:v for k,v in assertions.items() if k != 'description_scene'} == dict(
        counts=[dict(kind='circle',count=2)],no_text=True,objects={'circle': 2},objects_complete=True)
    assert assertions['description_scene']['inventory'] == {'circle':2}


def test_prose_does_not_authorize_undescribed_classes():
    assertions = description_assertions('Ein grauer Kreis mit dunklem Rand liegt oben im Bild.')
    validate_svg_assertions('<svg><circle cx="20" cy="20" r="5"/></svg>', assertions)
    with pytest.raises(DescriptionRejected, match='logical_object_count:all'):
        validate_svg_assertions('<svg><circle r="5"/><line x2="10" y2="20"/></svg>', assertions)


def test_unresolved_inventory_cannot_certify_any_drawing():
    with pytest.raises(DescriptionRejected, match='missing_described_object_inventory'):
        validate_svg_assertions('<svg><circle r="5"/></svg>', description_assertions('Ein technisches Motiv.'))


def test_svg_reference_cannot_hide_undescribed_shapes():
    with pytest.raises(DescriptionRejected, match='unsupported_inventory_element'):
        validate_svg_assertions('<svg><circle r="5"/><defs><rect id="extra" width="5" height="5"/></defs>'
                                '<use href="#extra"/></svg>', description_assertions('Ein Kreis.'))


def test_described_label_is_checked_as_content_not_only_as_an_element_count():
    assertions = description_assertions('Ein Kreis mit Beschriftung "R".')
    validate_svg_assertions('<svg><circle r="5"/><text>R</text></svg>', assertions)
    with pytest.raises(DescriptionRejected, match='wrong_described_labels'):
        validate_svg_assertions('<svg><circle r="5"/><text>M</text></svg>', assertions)


def test_adjacent_positioned_glyphs_form_one_label_without_accepting_distant_text():
    assertions = description_assertions('Ein Kreis mit Beschriftung "VOC".')
    svg = ('<svg><circle r="5"/><text x="10" y="20" font-size="10">V</text>'
           '<text x="17" y="20" font-size="10">O</text>'
           '<text x="24" y="20" font-size="10">C</text></svg>')
    validate_svg_assertions(svg, assertions)
    with pytest.raises(DescriptionRejected, match='wrong_described_labels'):
        validate_svg_assertions(svg.replace('x="24"', 'x="240"'), assertions)


def test_index_notation_requires_a_smaller_raised_native_index():
    assertions = description_assertions('Ein Kreis mit Beschriftung "CO^2".')
    svg = ('<svg><circle r="5"/><text x="10" y="20" font-size="10">CO</text>'
           '<text x="20" y="15" font-size="6">2</text></svg>')
    validate_svg_assertions(svg, assertions)
    for damaged in (svg.replace('y="15"', 'y="22"'), svg.replace('font-size="6"', 'font-size="10"')):
        with pytest.raises(DescriptionRejected, match='wrong_described_labels'):
            validate_svg_assertions(damaged, assertions)


@pytest.mark.parametrize('description', [
    'Pumpensymbol: Ein gefüllter Kreis mit Randkontur enthält ein kontrastierendes gefülltes Dreieck.',
    'Pumpensymbol: Kreis mit einem gefüllten Dreieck.',
    'Ein gefüllter Kreis mit einem kontrastierenden gefüllten Dreieck.',
])
def test_pump_description_counts_both_primitives_despite_adjectives(description):
    assertions = description_assertions(description)
    assert assertions['objects'] == {'circle': 1, 'triangle': 1}
    svg = '<svg><circle r="10"/><polygon points="0,0 8,0 4,8"/></svg>'
    validate_svg_assertions(svg, assertions)
    with pytest.raises(DescriptionRejected, match='logical_object_count:all:2:3'):
        validate_svg_assertions(svg.replace('</svg>', '<line x2="10"/></svg>'), assertions)


@pytest.mark.parametrize('phrase', ['kein gefüllter Kreis', 'kein blauer Kreis', 'ohne einen Kreis'])
def test_unquantified_nouns_do_not_reintroduce_negated_shapes(phrase):
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    assert description_object_limits('Ein Dreieck, '+phrase+'.') == {'triangle': 1}


def test_square_handle_replacement_does_not_add_the_replaced_circle():
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    assert description_object_limits('Kelle mit Quadrat anstelle von Kreis oben.') == {'square': 1, 'line': 1}
    assert description_object_limits('Keine Kelle. Ein Kreis mit Beschriftung "VOC".') == {'circle': 1}


def test_disk_and_quoted_capital_letter_are_both_declared_objects():
    assertions = description_assertions('Ein Griff führt zu einer hellen Kreisscheibe. '
        'Darin steht der einzelne dunkle Großbuchstabe "M".')
    assert assertions['labels'] == ['M']
    assert assertions['objects'] == {'line': 1, 'circle': 1, 'text': 1}


def test_diagonal_gradient_does_not_declare_a_diagonal_stroke():
    assertions = description_assertions('Ein Dreieck mit einem diagonalen Grauverlauf.')
    assert assertions['objects'] == {'triangle': 1}


def test_rectangular_field_and_its_two_chevron_legs_are_a_complete_inventory():
    assertions = description_assertions('Rechteckiges Feld mit dünnem Rahmen und vertikalem Farbverlauf. '
        'Eine offene Dachlinie besteht aus zwei geraden Schenkeln.')
    assert assertions['objects'] == {'rect': 1, 'line': 2}


def test_directed_triangles_do_not_imply_unmentioned_arrow_shafts():
    assertions = description_assertions('Zwei Dreiecke. Links ein blaues Dreieck mit Spitze nach oben. '
        'Rechts ein rotes Dreieck mit Spitze nach oben.')
    assert assertions['objects'] == {'triangle': 2}


def test_nested_rectangular_fields_declare_both_regions():
    assert description_assertions('Rechteckfläche mit heller rechteckiger Innenfläche.')['objects'] == {'rect': 2}


def test_zigzag_panel_inventory_preserves_both_rectangles_and_the_continuous_curve():
    description = ('Hochkantiges Rechteck mit grauem Rahmen. Eine regelmäßige Zickzacklinie. '
                   'Rechts ein schmales hohes ungefülltes Rechteck. Keine Schriftzeichen.')
    assertions = description_assertions(description)
    assert assertions['objects'] == {'rect': 2, 'zigzag': 1}
    shapes = ('<rect x="2" y="2" width="36" height="76" fill="none" stroke="#888"/>'
              '<rect x="25" y="10" width="8" height="60" fill="none" stroke="#555"/>'
              '<polyline points="5,5 12,15 5,25 12,35 5,45" fill="none"/>')
    svg = '<svg width="40" height="80">'+shapes+'</svg>'
    validate_svg_assertions(svg, assertions)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('12,35', '12,20'), assertions)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('</svg>', '<circle cx="20" cy="20" r="3"/></svg>'), assertions)


def test_genitive_circle_reference_declares_the_head_without_adding_another_head():
    assert description_assertions('Ein Griff liegt auf einer Symmetrieachse des Kreises.')['objects'] == {'line': 1, 'circle': 1}
    assert description_assertions('Ein Kreis. Der Griff liegt auf einer Symmetrieachse des Kreises.')['objects'] == {'circle': 1, 'line': 1}
    assert description_assertions('Kelle mit Quadrat anstelle von Kreis oben. '
        'Der Griff liegt auf einer Symmetrieachse des Kreises.')['objects'] == {'square': 1, 'line': 1}
    assert description_assertions('Ein Rechteck ohne Zickzacklinie.')['objects'] == {'rect': 1}


def test_crossbar_declarations_are_not_lost_when_a_previous_line_pair_is_referenced():
    description = ('Zwei schräge Linien. Beide Linien sind grau. '
                   'Ein waagerechter Querstrich und ein senkrechter Strich.')
    assertions = description_assertions(description)
    assert assertions['objects']=={'line':4}
    assert any('Querstrich' in evidence['text']
               for obj in assertions['description_scene']['objects'] for evidence in obj['evidence'])
    svg = ('<svg width="60" height="40"><line x1="5" y1="5" x2="15" y2="35" stroke="gray"/>'
           '<line x1="55" y1="5" x2="45" y2="35" stroke="gray"/>'
           '<line x1="20" y1="10" x2="40" y2="10" stroke="gray"/>'
           '<line x1="30" y1="10" x2="30" y2="30" stroke="gray"/></svg>')
    validate_svg_assertions(svg,assertions)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('<line x1="30" y1="10" x2="30" y2="30" stroke="gray"/>',''),assertions)


def test_reference_inheritance_keeps_the_head_when_adding_a_scripted_label():
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    reflection = Reflection({'ZZ1234': 'Ein grauer Kreis mit grauem Rand.',
                             'neutral': 'Wie ZZ1234, Text "CO^2" (die 2 ist hochgestellt).'})
    _, params = reflection.parse_description('neutral', 'neutral.png')
    assertions = params['language_assertions']
    assert assertions['objects'] == {'circle': 1, 'text': 1}
    assert assertions['labels'] == ['CO^2']
    validate_svg_assertions('<svg width="48" height="48"><circle cx="24" cy="24" r="18" fill="#aaa" stroke="#777"/>'
        '<text x="12" y="28" font-size="12">CO</text>'
        '<text x="28" y="22" font-size="7">2</text></svg>', assertions)


def test_native_path_subsegments_count_as_the_described_plus_symbol_only():
    assertions = description_assertions('Ein Rechteck mit einer Diagonale und einem Pluszeichen.')
    svg = ('<svg width="80" height="80"><rect x="2" y="2" width="76" height="76"/>'
           '<line x1="2" y1="78" x2="78" y2="2"/>'
           '<path d="M 8 12 H 18 M 13 7 V 17" fill="none" stroke="black"/></svg>')
    validate_svg_assertions(svg, assertions)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('</svg>', '<path d="M 8 25 H 18" fill="none" stroke="black"/></svg>'), assertions)


def test_composite_shape_words_declare_the_native_objects_and_reject_extras():
    arrow = description_assertions('Eine dreieckige Spitze über einem rechteckigen vertikalen Schaft.')
    assert arrow['objects'] == {'triangle': 1, 'rect': 1}
    validate_svg_assertions('<svg width="60" height="80"><polygon points="30,4 8,26 52,26"/>'
        '<rect x="22" y="30" width="16" height="44"/></svg>', arrow)
    hook = description_assertions('Ein Haken vor einer Checkbox.')
    assert hook['objects'] == {'rect': 1, 'checkmark': 1}
    svg = ('<svg width="60" height="60"><rect x="14" y="22" width="28" height="29"/>'
           '<polygon points="10,20 26,31 49,3 55,7 27,44 7,25"/></svg>')
    validate_svg_assertions(svg, hook)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('26,31', '26,4'), hook)
    assert description_assertions('Ein Quadrat mit einem schrägen Strich und einem quadratischen Punkt.')['objects'] == {'square': 2, 'line': 1}
    assert description_assertions('Ein Kreis ohne quadratischen Punkt.')['objects'] == {'circle': 1}
    assert description_assertions('Ein Kreis mit zwei schrägen Linien, einem waagerechten Querstrich '
        'und einem senkrechten Strich.')['objects'] == {'circle': 1, 'line': 4}


def test_independent_paints_on_the_same_tube_field_do_not_add_an_object():
    description = ('Röhre oben und unten grau; vertikaler Verlauf von gelbgrün nach dunkelgrün. '
                   'Gesamter Farbverlauf: links dunkel, Mitte hell, rechts dunkel (Röhreneffekt)')
    assertions = description_assertions(description)
    assert assertions['objects'] == {'rect': 3}
    assert not assertions.get('inventory_error')
    svg = ('<svg width="40" height="100"><defs><linearGradient id="body"><stop offset="0" stop-color="green"/></linearGradient>'
           '<linearGradient id="shade"><stop offset="0" stop-color="black" stop-opacity=".2"/></linearGradient></defs>'
           '<rect x="5" y="5" width="30" height="90" fill="url(#body)"/>'
           '<rect x="5" y="5" width="30" height="90" fill="url(#shade)"/>'
           '<rect x="5" y="5" width="30" height="8" fill="grey"/>'
           '<rect x="5" y="87" width="30" height="8" fill="grey"/></svg>')
    validate_svg_assertions(svg, assertions)
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(svg.replace('</svg>', '<circle cx="20" cy="50" r="5"/></svg>'), assertions)


def test_attached_disk_arrow_components_do_not_become_separate_objects():
    from tests.test_right_disk_arrow_runtime import DESCRIPTION
    assert description_assertions(DESCRIPTION)['objects'] == {'circle': 1, 'polygon': 1}
    assert description_assertions(DESCRIPTION+' Ein Rechteck.')['objects'] == {'circle': 1, 'polygon': 1, 'rect': 1}


def test_compound_valve_and_step_diagram_declare_every_native_component():
    from tests.test_three_way_valve_runtime import DESCRIPTION as valve
    from tests.test_perception_diagram_family_seed import DESCRIPTION as diagram
    assert description_assertions(valve)['objects'] == dict(line=1, square=1, diagonal=2, triangle=3)
    assert description_assertions(diagram)['objects'] == dict(diagonal=2, circle=1, rect=1, line=3)


def test_named_native_curves_and_round_points_survive_complete_inventory_checks():
    assert description_assertions('Ein Kreis mit zwei Linien und einer offenen Spirale.')['objects'] == dict(circle=1,line=2,path=1)
    assert description_assertions('Ein Kreis mit einem runden Punkt.')['objects'] == dict(circle=2)
    assert description_assertions('Ein Kreis ohne runden Punkt.')['objects'] == dict(circle=1)
    assert description_assertions('Eine gefüllte Flamme. Eine kleinere helle Flamme liegt im Inneren.')['objects'] == dict(polygon=2,path=2)


@pytest.mark.parametrize('corners',['abgerundeten Ecken','runden Ecken'])
def test_warning_components_include_an_unquantified_rounded_stroke(corners):
    text = ('Eine Kreisscheibe enthält ein aufrechtes Warndreieck mit '+corners+'. '
            'Darin ein Ausrufezeichen aus senkrechtem gerundetem Strich und getrenntem rundem Punkt.')
    assert description_assertions(text)['objects'] == dict(circle=2,triangle=1,line=1)
    assert description_assertions(text+' Ein Rechteck.')['objects']['rect'] == 1


@pytest.mark.parametrize('arc',['eines U-Bogens','eines oberen Halbkreises','einem Halbkreis'])
def test_inflected_arc_nouns_keep_the_native_curve(arc):
    text = 'Ein senkrechter rechteckiger Schaft steht oberhalb '+arc+'.'
    assert description_assertions(text)['objects'] == dict(rect=1,path=1)


def test_named_sine_axes_and_curve_declare_their_native_parts():
    text = ('Ein Achsendiagramm: eine senkrechte y-Achse und eine waagerechte x-Achse. '
            'Darüber eine dünne farbige Sinuskurve. Keine weiteren Objekte.')
    assert description_assertions(text)['objects'] == dict(line=2,path=1)
    assert description_assertions(text+' Ein Kreis.')['objects']['circle'] == 1


def test_a_native_two_leg_checkmark_and_its_coincident_contour_are_one_object():
    assertions=description_assertions('Ein Haken. Keine weiteren Objekte.')
    path='<path d="M 4 12 L 10 20 L 30 2" fill="none" stroke="green" stroke-width="3"/>'
    svg='<svg>'+path.replace('green','gray').replace('width="3"','width="4"')+path+'</svg>'
    validate_svg_assertions(svg,assertions)
    for damaged in (svg.replace('</svg>',path.replace('4 12','5 12')+'</svg>'),
                    svg.replace('L 10 20','L 10 1')):
        with pytest.raises(DescriptionRejected):
            validate_svg_assertions(damaged,assertions)


def test_small_native_nozzle_symmetry_keeps_serialized_coordinate_precision():
    from src.iCCModules.imageCompositeConverterRepresentation import logical_inventory
    svg=('<svg width="40" height="80"><polygon fill="gray" points="'
         '5.695312,68.951562 6.468047,69.012500 7.903125,69.012500 '
         '7.903125,69.987500 6.468047,69.987500 5.695312,70.048438"/></svg>')
    assert logical_inventory(svg,{'nozzle':1})=={'nozzle':1}
    assert logical_inventory(svg.replace('7.903125,69.987500','7.903125,69.98'),{'nozzle':1}).get('nozzle',0)==0


def test_window_cross_counts_both_bars_when_adjectives_share_the_noun():
    text='Ein Rechteck mit einem Kreuz aus einem waagerechten und einem senkrechten Steg.'
    assert description_assertions(text)['objects']==dict(rect=1,line=2)
    assert description_assertions(text+' Eine Linie.')['objects']==dict(rect=1,line=3)


@pytest.mark.parametrize('path',[
    'artifacts/evaluation/spray_panel_v1/description.txt',
    'artifacts/evaluation/spray_panel_dashed_v2/description.txt',
    'tests/fixtures/descriptions/spray_panel_workbench_user.txt',
])
def test_explicit_spray_group_count_expands_all_parts_without_erasing_additions(path):
    from pathlib import Path
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    text=(Path(__file__).resolve().parents[1]/path).read_text(encoding='utf-8')
    assertions=description_assertions(text)
    assert not assertions.get('inventory_error'),dict(assertions=assertions,
        declared_parts=description_object_limits(normalize_description(text)))
    assert assertions['objects']==dict(rect=2,bar=1,line=15,nozzle=5)
    for extra in (' Ein Rechteck.',' Eine Linie.'):
        assert description_assertions(text+extra).get('inventory_error')=='unsupported_spray_inventory'


def test_a_central_dot_declares_one_native_circle():
    description = ('Rechteck hochkant, graue Umrandung. Graue Diagonale von unten links '
                   'nach oben rechts, in der Mitte ein dunkelgrauer Punkt. '
                   'Farbverlauf Hintergrund: Dunkelgrau, hellgrau, dunkelgrau')
    assert description_assertions(description)['objects'] == dict(rect=1, diagonal=1, circle=1)
    assert description_assertions('Ein Kreis ohne einen dunkelgrauen Punkt.')['objects'] == dict(circle=1)
    assert description_assertions('Ein Kreis und zwei Dreiecke, welche sich in einem Punkt berühren.')['objects'] == dict(circle=1, triangle=2)
    assert description_assertions('Drei Dreiecke mit einem gemeinsamen Punkt und ein Kreis.')['objects'] == dict(circle=1, triangle=3)


@pytest.mark.parametrize('ending', ['Ohne Griff oder weitere Objekte.', 'Keine weiteren Objekte.',
                                     'Ohne Text und zusätzliche Formen.'])
def test_shared_negation_does_not_declare_additional_objects(ending):
    assertions = description_assertions('Ein Kreis. '+ending)
    assert not assertions.get('inventory_error'), assertions
    assert assertions['objects'] == {'circle': 1}


@pytest.mark.parametrize('ending', ['Ohne Griff aber weitere Objekte.',
                                     'Keine weiteren Objekte. Zusätzliche Formen.'])
def test_positive_additions_are_not_hidden_by_another_negative_clause(ending):
    assertions = description_assertions('Ein Kreis. '+ending)
    assert assertions.get('inventory_error') == 'unresolved_described_object_inventory'
