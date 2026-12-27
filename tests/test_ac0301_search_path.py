"""Prepared search-path regressions with renderers/optimizers replaced by spies."""
import time
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src import imageConverterDraftSearch as search_module
from src.imageConverterSample import repair_sample_contract
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import program_svg, STRIDE
from src.imageConverterParameterSpace import active_fields

DESCRIPTION = ('Kreis mit grauem Rand und roter Füllung. Im Kreis eingeschrieben ist ein Dreieck '
               'mit weissem Rand ohne Füllung mit einer Ecke nach oben. '
               'Alle Ecken des Dreiecks berühren den Kreisrand. Die untere Seite ist waagerecht. '
               'Die Form ist symmetrisch bezüglich einer vertikalen Symmetrieachse.')
BAD = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
       '<circle cx="50" cy="50" r="40" fill="#dd1144" stroke="#808080" stroke-width="2"/>'
       '<polygon points="50,60 45,45 55,45" fill="none" stroke="#ffffff" stroke-width="2"/></svg>')


def model():
    program=search_module.declared_program(DESCRIPTION)
    assert program is not None
    values=np.full((2,STRIDE),.5)
    return program,values


def test_bad_current_sample_is_repaired_before_becoming_a_search_baseline():
    repaired=repair_sample_contract(BAD,DESCRIPTION,100,100)
    assert repaired!=BAD
    validate_svg_assertions(repaired,description_assertions(DESCRIPTION))


def test_invalid_existing_starts_never_reach_the_renderer(monkeypatch):
    from src import imageConverterSample as sample
    monkeypatch.setattr(sample,'render_svg',lambda *args:pytest.fail('invalid start reached renderer'))
    monkeypatch.setattr(search_module,'hypotheses',lambda *args:[])
    result=search_module.search(np.zeros((100,100,3),dtype=np.uint8),DESCRIPTION,
        deadline=time.time()+60,seed=1,consider=lambda *args:pytest.fail('invalid result published'),
        progress=lambda *args:None,initial_svg=BAD,initial_svgs=[BAD])
    assert result['evaluations']==0


def test_permuted_model_still_paints_the_triangle_above_the_filled_circle():
    program,values=model()
    program=dict(program,objects=list(reversed(program['objects'])))
    candidate=program_svg(program,values[::-1],100,100)
    validate_svg_assertions(candidate,description_assertions(DESCRIPTION))
    tags=[n.tag.rsplit('}',1)[-1] for n in ET.fromstring(candidate)]
    assert tags.index('circle')<tags.index('polygon')
    root=ET.fromstring(candidate)
    circle=root.find('{*}circle')
    root.remove(circle)
    root.append(circle)
    with pytest.raises(ValueError):
        validate_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(DESCRIPTION))


def test_circle_gray_tone_and_width_cover_a_range_without_changing_triangle_rules():
    program,values=model()
    ci=next(i for i,o in enumerate(program['objects']) if o['kind']=='circle')
    fields=active_fields(program,False)[ci]
    assert 5 in fields and 9 in fields
    assert 10 not in fields and 11 not in fields
    strokes,widths=set(),set()
    for tone,width in [(.15,.15),(.5,.45),(.85,.8)]:
        values[ci,9]=tone
        values[ci,5]=width
        candidate=program_svg(program,values,100,100)
        validate_svg_assertions(candidate,description_assertions(DESCRIPTION))
        circle=ET.fromstring(candidate).find('{*}circle')
        strokes.add(circle.get('stroke'));widths.add(circle.get('stroke-width'))
    assert len(strokes)==3 and len(widths)==3


@pytest.mark.parametrize('attribute,color',[('stroke','#9977cc'),('fill','#33aa44')])
def test_wrong_circle_color_cannot_pass_the_contract(attribute,color):
    program,values=model()
    root=ET.fromstring(program_svg(program,values,100,100))
    root.find('{*}circle').set(attribute,color)
    with pytest.raises(ValueError):
        validate_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(DESCRIPTION))


def test_local_fitter_keeps_contact_white_sides_and_direction_while_varying_rim(monkeypatch):
    from src.imageConverterSampleCircleTriangle import fit_template
    from src.iCCModules import imageCompositeConverterFallbackCurves as optimizer
    program,values=model()
    candidates=[]
    def simplex(start,steps,objective,stop,**kwargs):
        for tone,width in [(40.,1.),(180.,4.)]:
            p=start.copy()
            p[4]=1.  # Cannot detach the inscribed triangle.
            p[5]=width
            p[10:13]=tone
            p[13:16]=0.  # Cannot darken a prescribed white contour.
            objective(p)
    monkeypatch.setattr(optimizer,'_simplex',simplex)
    fit_template(program_svg(program,values,100,100),100,100,
                 lambda svg:candidates.append(svg) or 0.,deadline=time.monotonic()+60,
                 session=SimpleNamespace(reason=lambda:None),assertions=description_assertions(DESCRIPTION))
    assert candidates
    for candidate in candidates:
        validate_svg_assertions(candidate,description_assertions(DESCRIPTION))
    circles=[ET.fromstring(c).find('{*}circle') for c in candidates[-2:]]
    assert circles[0].get('stroke')!=circles[1].get('stroke')
    assert circles[0].get('stroke-width')!=circles[1].get('stroke-width')



def test_native_rim_edit_is_projected_instead_of_freezing_the_search():
    program,values=model()
    source=ET.fromstring(program_svg(program,values,100,100))
    old=source.find('{*}circle').get('stroke')
    source.find('{*}circle').set('stroke','#b08080')
    candidate,repaired=search_module.constrain_search_proposal(
        ET.tostring(source,encoding='unicode'),program,description_assertions(DESCRIPTION),100,100)
    assert repaired is not None
    validate_svg_assertions(candidate,description_assertions(DESCRIPTION))
    assert ET.fromstring(candidate).find('{*}circle').get('stroke')!=old
