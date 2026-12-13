"""General primitives, their relationships, and dispatch without motif fitters."""
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch, SearchPolicy, image_search
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
from src.iCCModules.imageCompositeConverterPrimitiveAssembly import (
    assembly_program, fit_primitive_assembly, observe_circles, observe_lines, observe_text,
)
from src.iCCModules.imageCompositeConverterSceneProgram import validate_program_svg
from tools.run_plan_b_variations import render, measure_quality


def fit(image, description):
    h,w = image.shape[:2]
    session = ImageSearch(SearchPolicy(),seed=0,render_budget=4096)
    session.bind_reference(image)
    with image_search(session):
        return fit_primitive_assembly(w,h,description=description,image=image,render_fn=render,
            error_fn=lambda a,b:float(np.mean(abs(a.astype(float)-b.astype(float)))))


def source(direction, label=None, fill='#e5e5e5', width=96, height=96):
    angle = dict(rechts=0.,links=math.pi,oben=-math.pi/2,unten=math.pi/2)[direction]
    unit = np.array([math.cos(angle),math.sin(angle)])
    center = np.array([width/2,height/2])-unit*8
    start,end = center+unit*22,center+unit*40
    text = '' if label is None else (
        f'<text x="{center[0]}" y="{center[1]+6}" text-anchor="middle" '
        f'font-family="Arial" font-weight="700" font-size="18" fill="#333333">{label}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
        f'<rect width="{width}" height="{height}" fill="white"/>'
        f'<circle cx="{center[0]}" cy="{center[1]}" r="22" fill="{fill}" stroke="#666666" stroke-width="2"/>'
        f'<line x1="{start[0]}" y1="{start[1]}" x2="{end[0]}" y2="{end[1]}" stroke="#666666" stroke-width="2"/>'
        +text+'</svg>')


@pytest.mark.parametrize('direction',['rechts','links','oben','unten'])
@pytest.mark.parametrize('label',[None,'rH','T7'])
def test_reuses_primitives_for_directions_and_known_strings(direction,label):
    description = f'Kreisrunde Kelle mit Griff nach {direction}.'
    if label:
        description += f' Im Inneren des Kreises ist "{label}" geschrieben.'
    image = render(source(direction,label),96,96)
    result = fit(image,description)
    assert result is not None
    assert result['source']=='primitive_assembly_v1'
    assert measure_quality(image,result['svg'])['satisfactory']
    validate_svg_assertions(result['svg'],description_assertions(description))
    validate_program_svg(result['svg'],result['program'])
    assert len(ET.fromstring(result['svg']).findall('{*}text'))==int(label is not None)


def test_explicit_primitives_compile_same_relations_as_kelle():
    descriptions = [
        'Kreisrunde Kelle mit Griff nach rechts. Im Inneren des Kreises ist "rH" geschrieben.',
        'Kreisrunde Kelle mit Griff nach rechts und hellgrauem Kreishintergrund. '
        'Im Inneren des Kreises ist "rH" geschrieben.',
        'Links Kreis mit dunkelgrauem Rand und hellgrauem Kreishintergrund. '
        'Rechts waagerechte dunkelgraue horizontale Linie. '
        'Die Linie setzt rechts am Kreisrand an. Im Inneren des Kreises ist "rH" geschrieben.',
    ]
    signatures = []
    for description in descriptions:
        program = assembly_program(description)
        assert program is not None
        kinds = {o['id']:o['kind'] for o in program['objects']}
        signatures.append({(r['kind'],tuple(kinds[key] for key in r['objects']),r.get('direction'))
                           for r in program['relations']})
    assert all(signature=={('inside',('circle','text'),None),('attached',('circle','line'),0.)}
               for signature in signatures)


def test_circle_line_and_text_observers_work_independently():
    circle = render('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        '<rect width="64" height="64" fill="white"/>'
        '<circle cx="27" cy="31" r="18" fill="#dddddd" stroke="#444444" stroke-width="2"/></svg>',64,64).astype(float)
    mask = np.max(abs(circle-255),axis=2)>45
    circles = observe_circles(circle,mask)
    assert len(circles)==1
    assert np.linalg.norm(circles[0]['center']-[27,31])<1
    line = render('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        '<rect width="64" height="64" fill="white"/>'
        '<line x1="10" y1="12" x2="50" y2="42" stroke="#444444" stroke-width="2"/></svg>',64,64).astype(float)
    lines = observe_lines(line,np.max(abs(line-255),axis=2)>45,[])
    assert len(lines)==1
    assert abs(lines[0]['angle']-math.atan2(30,40))<.05
    glyphs = render('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        '<rect width="64" height="64" fill="white"/>'
        '<text x="12" y="40" font-family="Arial" font-size="22" fill="#444444">rH</text></svg>',64,64).astype(float)
    text = observe_text(glyphs,np.array([255,255,255]))
    assert text is not None and min(text['size'])>10


@pytest.mark.parametrize('description',['Ein Kreis.','Eine horizontale Linie.','Text "rH".'])
def test_single_primitive_does_not_require_other_kinds(description):
    if 'Kreis' in description:
        primitive = '<circle cx="32" cy="32" r="19" fill="#dddddd" stroke="#555555" stroke-width="2"/>'
    elif 'Linie' in description:
        primitive = '<line x1="10" y1="32" x2="54" y2="32" stroke="#555555" stroke-width="2"/>'
    else:
        primitive = '<text x="18" y="40" font-family="Arial" font-weight="700" font-size="24" fill="#555555">rH</text>'
    image = render('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        '<rect width="64" height="64" fill="white"/>'+primitive+'</svg>',64,64)
    result = fit(image,description)
    assert result is not None
    assert measure_quality(image,result['svg'])['satisfactory']


def test_unconnected_line_is_not_forced_to_a_circle():
    program = assembly_program('Links ein Kreis. Rechts eine horizontale Linie.')
    assert program is not None
    assert not any(r['kind']=='attached' for r in program['relations'])


def test_two_separate_circles_use_the_same_primitive_observer():
    image = render('<svg xmlns="http://www.w3.org/2000/svg" width="120" height="64">'
        '<rect width="120" height="64" fill="white"/>'
        '<circle cx="29" cy="32" r="18" fill="#dddddd" stroke="#555555" stroke-width="2"/>'
        '<circle cx="90" cy="32" r="15" fill="#cccccc" stroke="#555555" stroke-width="2"/></svg>',120,64)
    result = fit(image,'Zwei Kreise nebeneinander.')
    assert result is not None
    assert len(ET.fromstring(result['svg']).findall('{*}circle'))==2
    assert measure_quality(image,result['svg'])['satisfactory']


@pytest.mark.parametrize('mutation',['detached','wrong_direction','outside','missing_text'])
def test_relationship_checks_reject_broken_export(mutation):
    description = 'Kreisrunde Kelle mit Griff nach rechts. Im Inneren des Kreises ist "rH" geschrieben.'
    program = assembly_program(description)
    root = ET.fromstring(source('rechts','rH'))
    line,text = root.find('{*}line'),root.find('{*}text')
    if mutation=='detached':
        line.set('x1',str(float(line.get('x1'))+3))
    elif mutation=='wrong_direction':
        line.set('y2',str(float(line.get('y2'))+6))
    elif mutation=='outside':
        text.set('x','85')
    else:
        root.remove(text)
    with pytest.raises(ValueError):
        validate_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(description))
    assert program is not None


def test_text_containment_uses_transformed_glyph_bounds_and_inherited_font():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg"><g font-family="Courier New" '
        'font-size="20" font-weight="400" text-anchor="middle" transform="translate(30 40) scale(1.2 .8)">'
        '<text x="0" y="0">rH</text></g></svg>')
    shape = native_scene_geometry(svg)[0]
    from src.iCCModules.imageCompositeConverterTextGeometry import text_bounds
    x0,y0,x1,y1 = text_bounds('rH',20,'Courier New',400,'middle')
    np.testing.assert_allclose(shape['center'],[(x0+x1)*.6+30,(y0+y1)*.4+40])
    assert len(shape['corners'])==4


def test_runtime_selects_general_assembly_without_legacy_fitters(monkeypatch):
    import cv2
    import src.iCCModules.imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    root = Path(__file__).resolve().parents[1]
    image = cv2.imread(str(root/'artifacts/images_to_convert/AC0849_M.jpg'))
    description = next(n.get('beschreibung') for n in ET.parse(
        root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml').iter('bild') if n.text=='AC0849_M.jpg')
    def forbidden(*args,**kwargs):
        raise AssertionError('A legacy motif fitter must not be needed')
    for name in ('fit_labeled_disk','fit_short_label_disk','fit_plain_disk','fit_stem_disk'):
        monkeypatch.setattr(runtime,name,forbidden)
    session = ImageSearch(SearchPolicy(),seed=0,render_budget=4096)
    session.bind_reference(image)
    h,w = image.shape[:2]
    with image_search(session):
        selection = ModelSelection(image,description,render)
        def propose(fitter):
            return fitter(w,h,description=description,image=image,render_fn=render,
                error_fn=lambda a,b:float(np.mean(abs(a.astype(float)-b.astype(float)))))
        outcome = selection.run((name,lambda fitter=fitter:propose(fitter),None)
                                for fitter,name in runtime.scene_reconstruction_fitters())
    assert outcome.state=='passed'
    assert outcome.model=='primitive_assembly'
    assert len(selection.report()['attempts'])==1


def test_unsupported_inventory_does_not_become_partial_assembly():
    assert assembly_program('Ein Kreis und ein Dreieck.') is None
    assert assembly_program('Kreisrunde Kelle mit Griff nach rechts. '
        'Die Form ist spiegelsymmetrisch bez\u00fcglich einer horizontalen Symmetrieachse. '
        'Im Inneren des Kreises ist "rH" geschrieben.') is None
    assert assembly_program('Zwei Kreise und eine Linie. Die Linie setzt rechts am Kreisrand an.') is None
