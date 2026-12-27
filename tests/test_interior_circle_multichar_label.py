"""Interior writing declares the complete label, including mixed case."""
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    DescriptionRejected, description_assertions, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterSceneProgram import scene_program


@pytest.mark.parametrize('label', ['rH', 'AB', 'x2'])
def test_interior_circle_writing_preserves_multichar_label(label):
    description = f'Kreisrunde Kelle mit Griff nach rechts. Im Inneren des Kreises ist "{label}" geschrieben.'
    assertions = description_assertions(description)
    assert assertions['labels'] == [label]
    assert assertions['objects'] == dict(circle=1, line=1, text=1)
    program = scene_program(description)
    assert program is not None
    assert any(o.get('label') == label for o in program['objects'])
    assert dict(kind='inside', objects=['circle_0', 'label_0']) in program['relations']
    assert dict(kind='attached', objects=['circle_0', 'line_0'], direction=0.) in program['relations']


@pytest.mark.parametrize('location', ['Im Kreis', 'Im Inneren des Kreises'])
@pytest.mark.parametrize('label', ['rH', 'AB', 'x2'])
def test_wird_geschrieben_requires_complete_interior_label(location, label):
    description = f'Kreisrunde Kelle mit Griff nach rechts. {location} wird "{label}" geschrieben.'
    assertions = description_assertions(description)
    assert assertions['labels'] == [label]
    assert assertions['objects'] == dict(circle=1, line=1, text=1)
    program = scene_program(description)
    assert program is not None
    assert dict(kind='inside', objects=['circle_0', 'label_0']) in program['relations']
    assert any(obj.get('label') == label for obj in program['objects'])
    assert any(relation['kind'] == 'inside' for relation in
               assertions['description_scene']['relations'])
    missing = '<svg><circle cx="10" cy="10" r="8"/><line x1="18" y1="10" x2="30" y2="10"/></svg>'
    with pytest.raises(DescriptionRejected):
        validate_svg_assertions(missing, assertions)


@pytest.mark.parametrize('folder', ['images_to_convert', 'descriptions'])
def test_ac0849_l_catalog_enters_labelled_circle_assembly_without_text_symmetry(folder):
    from src.iCCModules.imageCompositeConverterPrimitiveAssembly import assembly_program
    root = Path(__file__).resolve().parents[1]
    description = next(node.get('beschreibung') for node in ET.parse(
        root/'artifacts'/folder/'Finale_Wurzelformen_V3.xml').iter('bild')
        if node.text == 'AC0849_L.jpg')
    assertions = description_assertions(description)
    assert assertions['labels'] == ['rH']
    assert assertions['objects'] == dict(circle=1, line=1, text=1)
    program = assembly_program(description)
    assert program is not None
    assert not program.get('symmetry_axes')
    assert any(obj.get('label') == 'rH' for obj in program['objects'])
    assert any(relation['kind'] == 'inside' for relation in program['relations'])
    assert any(relation['kind'] == 'attached' and relation['direction'] == 0.
               for relation in program['relations'])


def test_ac0849_l_existing_template_satisfies_catalog_description():
    from src.imageConverterSample import prepare_sample
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory
    root = Path(__file__).resolve().parents[1]
    description = next(node.get('beschreibung') for node in ET.parse(
        root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
        if node.text == 'AC0849_L.jpg')
    assertions = description_assertions(description)
    svg = prepare_sample((root/'artifacts/samples/AC0849_L.svg').read_bytes(), 45, 25)
    validate_search_inventory(svg, assertions)
    validate_svg_assertions(svg, assertions)


def test_catalog_ac0849_m_requires_label_in_saved_candidate():
    root = Path(__file__).resolve().parents[1]
    missing_label = '<svg xmlns="http://www.w3.org/2000/svg"><circle cx="10" cy="10" r="8"/><line x1="18" y1="10" x2="30" y2="10"/></svg>'
    for relative in ('artifacts/images_to_convert/Finale_Wurzelformen_V3.xml',
                     'artifacts/descriptions/Finale_Wurzelformen_V3.xml'):
        node = next(n for n in ET.parse(root / relative).iter('bild')
                    if n.text == 'AC0849_M.jpg')
        assertions = description_assertions(node.attrib['beschreibung'])
        assert assertions['labels'] == ['rH']
        assert assertions['objects']['text'] == 1
        with pytest.raises(DescriptionRejected):
            validate_svg_assertions(missing_label, assertions)


def test_real_ac0849_m_raster_preserves_label_and_right_stem():
    import cv2
    import numpy as np
    from src.iCCModules.imageCompositeConverterPrimitiveAssembly import fit_primitive_assembly
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
    from tools.run_plan_b_variations import render, measure_quality

    root = Path(__file__).resolve().parents[1]
    image = cv2.imread(str(root / 'artifacts/images_to_convert/AC0849_M.jpg'))
    description = next(n.get('beschreibung') for n in ET.parse(
        root / 'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild')
        if n.text == 'AC0849_M.jpg')
    h, w = image.shape[:2]
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
    session = ImageSearch(SearchPolicy(), seed=73056869, render_budget=4096)
    session.bind_reference(image)
    with image_search(session):
        result = fit_primitive_assembly(w, h, description=description, image=image, render_fn=render,
            error_fn=lambda a, b: float(np.mean(np.abs(a.astype(float)-b.astype(float)))))
    assert result is not None
    assert measure_quality(image, result['svg'])['satisfactory']
    validate_svg_assertions(result['svg'], description_assertions(description))
    svg = ET.fromstring(result['svg'])
    circle, line = svg.find('{*}circle'), svg.find('{*}line')
    assert svg.find('{*}text').text == 'rH'
    assert float(line.get('y1')) == float(line.get('y2'))
    assert float(line.get('x2')) > float(line.get('x1')) > float(circle.get('cx'))
    assert abs(float(line.get('x1')) - float(circle.get('cx')) - float(circle.get('r'))) < .001
    assert fit_primitive_assembly(w, h, description=description+' Ein Dreieck.', image=image,
        render_fn=render, error_fn=lambda a, b: 0.) is None


@pytest.mark.parametrize('label',['rH','AB'])
def test_form_symmetry_binds_the_stem_axis_without_mirroring_text(label):
    from src.iCCModules.imageCompositeConverterPrimitiveAssembly import assembly_program
    description = ('Kreisrunde Kelle mit einem waagerechten Griff nach rechts. '
                   f'Im Kreis wird "{label}" geschrieben. '
                   'Die Form ist spiegelsymmetrisch bezüglich einer horizontalen Symmetrieachse.')
    program = assembly_program(description)
    assert program is not None and not program.get('symmetry_axes')
    assert any(relation['kind']=='axial' for relation in program['relations'])
    svg = ('<svg width="40" height="25"><circle cx="10" cy="10" r="8" fill="#dddddd"/>'
           '<line x1="18" y1="10" x2="30" y2="10" stroke="black"/>'
           f'<text x="10" y="12" font-size="4" text-anchor="middle">{label}</text></svg>')
    validate_svg_assertions(svg,description_assertions(description))
    with pytest.raises(ValueError):
        validate_svg_assertions(svg.replace('y2="10"','y2="12"'),description_assertions(description))
    with pytest.raises(ValueError):
        validate_svg_assertions(svg,description_assertions(description.replace('horizontalen','vertikalen')))
