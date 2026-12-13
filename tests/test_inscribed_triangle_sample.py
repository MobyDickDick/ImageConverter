"""The actual circle/triangle description must allow template refinement."""
from pathlib import Path

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.imageConverterSample import refine

DESCRIPTION = ('Kreis mit grauem Rand und hellgrauem Hintergrund. Im Kreis eingeschrieben '
               'ist ein dunkelgraues Dreieck, welches den Kreisrand mit den Spitzen berührt. '
               'Die rechte Seite des Dreiecks ist senkrecht. Die Form ist symmetrisch '
               'bezüglich einer horizontalenSymmetrieebene.')
SAMPLE = '''<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">
<circle cx="20" cy="20" r="19" fill="#e6e6e6" stroke="#808080" stroke-width="1.4"/>
<path d="M 1,20 29.5,3.545 v 32.91 z" fill="none" stroke="#808080" stroke-width="1.4"/>
</svg>'''


def test_relative_clause_compiles_triangle_rim_contact():
    assertions = description_assertions(DESCRIPTION)
    validate_svg_assertions(SAMPLE, assertions)
    detached = SAMPLE.replace('M 1,20 29.5,3.545 v 32.91', 'M 8,20 26,10 v 20')
    with pytest.raises(ValueError):
        validate_svg_assertions(detached, assertions)


def test_actual_medium_raster_refines_larger_coordinate_template(tmp_path):
    source = Path(__file__).resolve().parents[1]/'artifacts/images_to_convert/AC0304_M_sia.jpg'
    sample = tmp_path/'sample.svg'
    sample.write_text(SAMPLE, encoding='utf-8')
    output = tmp_path/'result.svg'
    report = refine(source, sample, output, DESCRIPTION, 60, seed=304)
    assert not report.get('restarted_from_description')
    assert not report.get('description_error')
    assert report['final_mse'] < report['initial_mse']
    assert report['final_quality']['passed']
    validate_svg_assertions(output.read_text(encoding='utf-8'), description_assertions(DESCRIPTION))
