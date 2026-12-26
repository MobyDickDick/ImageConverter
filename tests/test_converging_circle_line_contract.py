"""Complete rim contacts and rejected neighbours survive real template search."""
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterSymmetricCircleLines import symmetric_circle_lines_spec


@pytest.mark.parametrize('noun', ['Dreieck', 'Dreiecks'])
def test_triangle_vertex_contact_keeps_both_observed_genitive_spellings(noun):
    text = f'Ein Kreis und ein Dreieck. Die drei Spitzen des {noun} berühren den Kreisrand.'
    scene = description_assertions(text)['description_scene']
    assert not scene['uncompiled_relations']
    assert [r['kind'] for r in scene['relations']] == ['vertices_on_circle']
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
           '<circle cx="20" cy="20" r="15" fill="#dddddd"/>'
           '<polygon points="20,5 7.009619,27.5 32.990381,27.5" fill="#777777"/></svg>')
    validate_svg_assertions(svg, description_assertions(text))
    with pytest.raises(ValueError):
        validate_svg_assertions(svg.replace('20,5', '20,8'), description_assertions(text))


@pytest.mark.parametrize('angle,axis', [(0.,'horizontalen'), (np.pi,'horizontalen'),
                                      (np.pi/2,'vertikalen'), (-np.pi/2,'vertikalen')])
def test_outline_symmetry_is_bound_without_inventing_a_tip_direction(angle, axis):
    from src.iCCModules import imageCompositeConverterGeometryIr as geometry
    from src.iCCModules.imageCompositeConverterPump import fit_pump_geometry
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    from tools.run_plan_b_variations import render
    points=np.array([[-18.,0.],[9.,np.sqrt(243.)],[9.,-np.sqrt(243.)]])
    rotation=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
    points=points@rotation.T+25.
    coordinates=' '.join(f'{x:.8f},{y:.8f}' for x,y in points)
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50">'
         '<rect width="50" height="50" fill="white"/>'
         '<circle cx="25" cy="25" r="18" fill="#599a64" stroke="#888888" stroke-width="1"/>'
         f'<polygon points="{coordinates}" fill="none" stroke="white" stroke-width="1.3"/></svg>')
    image=render(svg,50,50)
    text=('Kreis mit grauem Rand und grünem Hintergrund. Im Kreis ist ein weisses Dreieck ohne Hintergrund enthalten. '
          'Die Spitzen des Dreiecks berühren den Kreisrand. '
          f'Die Figur ist symmetrisch bezüglich einer {axis} Symmetrieachse.')
    fitted=fit_pump_geometry(geometry.buildGeometryIrFromDescriptionImpl(text), image=image, description=text,
        render_fn=lambda candidate:render(geometry.renderGeometryIrToSvgImpl(50,50,candidate),50,50),
        error_fn=lambda raster:float(np.square(image.astype(float)-raster).mean()))
    assert fitted is not None
    content=geometry.renderGeometryIrToSvgImpl(50,50,fitted['geometry_ir'])
    validate_svg_assertions(content,description_assertions(text))
    assert ModelSelection(image,text,render).consider('outline',dict(fitted,svg=content)).state=='passed'


def description(direction='unten', axis='vertikale'):
    return ('Kreis mit grauem Rand und zwei dunkelgrauen Linien, deren Enden den Kreisrand berühren. '
            f'Die Linien laufen gegen {direction} aufeinander zu. '
            f'Die Form ist symmetrisch in Bezug auf eine {axis} Symmetrieachse.')


@pytest.mark.parametrize('direction,axis', [('unten','vertikale'),('oben','senkrechte'),
                                          ('links','horizontale'),('rechts','waagerechte')])
def test_converging_chords_compile_and_preserve_rim_contacts_after_parameter_edits(direction, axis):
    from src.imageConverterDraftSearch import declared_program
    from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, program_svg
    text=description(direction,axis)
    spec=symmetric_circle_lines_spec(text)
    assert spec['narrower']==direction and spec['touches_rim']
    assertions=description_assertions(text)
    assert not assertions['description_scene']['uncompiled_relations']
    program=declared_program(text)
    assert program is not None
    values=np.full((3,STRIDE),.5)
    for field in (0,2,3,4,8):
        proposal=values.copy();proposal[1,field]=.3
        svg=program_svg(program,proposal,80,65)
        validate_svg_assertions(svg,assertions)
        root=ET.fromstring(svg)
        line=root.find('.//{*}line')
        line.set('x1',str(float(line.get('x1'))+5))
        with pytest.raises(ValueError):
            validate_svg_assertions(ET.tostring(root,encoding='unicode'),assertions)


@pytest.mark.parametrize('text', [description()+' Ein Quadrat.',
    description().replace('berühren.','nicht berühren.'),
    description('links','vertikale'),description('oben','horizontale')])
def test_incomplete_or_conflicting_converging_contract_is_not_silently_accepted(text):
    assert symmetric_circle_lines_spec(text) is None


def test_reported_catalog_description_repairs_native_template_without_filename_binding():
    from src.imageConverterSample import repair_sample_contract
    root=Path(__file__).resolve().parents[1]
    text=next(n.get('beschreibung') for n in ET.parse(
        root/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild')
        if (n.text or '').strip()=='AC0203.jpg')
    template=(root/'artifacts/samples/AC0203.svg').read_text(encoding='utf-8')
    svg=repair_sample_contract(template,text,50,50)
    validate_svg_assertions(svg,description_assertions(text))
    assert len(ET.fromstring(svg).findall('.//{*}line'))==2


def test_invalid_native_neighbour_does_not_abort_or_replace_valid_deliverable(tmp_path,monkeypatch):
    from src import imageConverterSample as sample
    from src import imageConverterDraftSearch as draft
    from src import imageConverterSampleTriangles as triangles
    from src import imageConverterSampleCircleTriangle as circle_triangle
    from src.iCCModules import imageCompositeConverterLineEvidence as lines
    import fitz,cv2
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">'
         '<circle cx="20" cy="20" r="12" fill="#cccccc" stroke="#888888"/></svg>')
    template=tmp_path/'template.svg';template.write_text(svg,encoding='utf-8')
    pixels=render_svg_to_numpy_inprocess(svg,40,40,fitz_module=fitz,np_module=np,cv2_module=cv2)
    source=tmp_path/'anonymous.png';Image.fromarray(pixels[:,:,::-1]).save(source)
    monkeypatch.setattr(lines,'fit_native_lines',lambda *a,**k:None)
    monkeypatch.setattr(triangles,'fit_triangles',lambda *a,**k:None)
    monkeypatch.setattr(circle_triangle,'fit_template',lambda *a,**k:None)
    visited=[]
    def search(*args,**kwargs):
        kwargs['consider']('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"/>',{})
        visited.append(True)
        return {'test_search_completed':True}
    monkeypatch.setattr(draft,'search',search)
    output=tmp_path/'result.svg'
    report=sample.refine(source,template,output,'Ein Kreis.',10,seed=0)
    assert visited and report['result'] and not report['description_error']
    validate_svg_assertions(output.read_text(encoding='utf-8'),description_assertions('Ein Kreis.'))


@pytest.mark.parametrize('ink',[30,80,130])
def test_stronger_matching_ink_is_not_line_erasure_but_fading_still_is(ink):
    import cv2
    from src.iCCModules.imageCompositeConverterLineEvidence import LineEvidence
    source=np.full((48,48,3),255,dtype=np.uint8)
    cv2.line(source,(16,7),(16,40),(180,180,180),1)
    evidence=LineEvidence(source)
    assert evidence.measure(source)['supported']
    stronger=np.full_like(source,255)
    cv2.line(stronger,(16,7),(16,40),(ink,ink,ink),1)
    assert evidence.measure(stronger)['passed']
    faded=np.full_like(source,255)
    cv2.line(faded,(16,7),(16,40),(250,250,250),1)
    assert not evidence.measure(faded)['passed']
    assert not evidence.measure(np.full_like(source,255))['passed']


def test_outline_fitter_preserves_declared_gray_rim_during_color_refinement():
    import cv2,fitz
    from src.iCCModules import imageCompositeConverterGeometryIr as geometry
    from src.iCCModules.imageCompositeConverterPump import fit_pump_geometry
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    root=Path(__file__).resolve().parents[1]
    text=next(n.get('beschreibung') for n in ET.parse(
        root/'artifacts/descriptions/Finale_Wurzelformen_V3.xml').iter('bild')
        if (n.text or '').strip()=='AC0304_2L_sia.jpg')
    source=cv2.imread(str(root/'artifacts/images_to_convert/AC0304_2L_sia.jpg'))
    height,width=source.shape[:2]
    def render(svg,w,h):
        return render_svg_to_numpy_inprocess(svg,w,h,fitz_module=fitz,np_module=np,cv2_module=cv2)
    fitted=fit_pump_geometry(geometry.buildGeometryIrFromDescriptionImpl(text),image=source,description=text,
        render_fn=lambda candidate:render(geometry.renderGeometryIrToSvgImpl(width,height,candidate),width,height),
        error_fn=lambda raster:float(np.square(source.astype(float)-raster).mean()/255**2))
    assert fitted is not None
    svg=geometry.renderGeometryIrToSvgImpl(width,height,fitted['geometry_ir'])
    circle=next(n for n in ET.fromstring(svg).iter() if n.tag.rsplit('}',1)[-1] in {'circle','ellipse'})
    ink=circle.get('stroke')
    assert ink[1:3]==ink[3:5]==ink[5:7]
    validate_svg_assertions(svg,description_assertions(text))
    assert ModelSelection(source,text,render).consider('outline',dict(fitted,svg=svg)).state=='passed'


def test_native_registration_cannot_trade_a_small_source_line_for_background_pixels():
    import cv2,fitz
    from src.iCCModules.imageCompositeConverterFilledSymbols import _register
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    from src.iCCModules.imageCompositeConverterLineEvidence import LineEvidence
    def svg(background,ink):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
                f'<rect width="64" height="64" fill="rgb({background},{background},{background})"/>'
                f'<line x1="8" y1="32" x2="55" y2="32" stroke="rgb({ink},{ink},{ink})" stroke-width="1"/></svg>')
    def render(s,w,h):
        return render_svg_to_numpy_inprocess(s,w,h,fitz_module=fitz,np_module=np,cv2_module=cv2)
    source=render(svg(235,180),64,64)
    evidence=LineEvidence(source)
    def build(p):return svg(235,235) if p[0]>.75 else svg(220 if p[0]>.25 else 200,180)
    mse=lambda a,b:float(np.square(a.astype(float)-b).mean())
    assert mse(source,render(build([1]),64,64)) < mse(source,render(build([.5]),64,64))
    result=_register([0.],1,build,lambda p:0<=p[0]<=1,source,render,mse,'line_retention_regression',
        refinement_steps=(),initial_candidates=([.5],[1.]),allow_portfolio=False)
    assert result is not None and result['parameters']==[.5]
    assert evidence.measure(result['rendered'])['passed']
    assert result['error']==mse(source,result['rendered'])


@pytest.mark.parametrize('side',['linken','rechten','oberen','unteren'])
def test_shared_triangle_tip_handle_and_circle_attachment_compile_as_one_contract(side):
    text=('Drei Dreiecke treffen sich in einer gemeinsamen Spitze. '
          f'Von der gemeinsamen Spitze führt ein gerader Griff zur {side} Seite einer Kreisscheibe.')
    scene=description_assertions(text)['description_scene']
    assert not scene['uncompiled_relations']
    assert any(r['kind']=='attached' and r['objects']==['circle_0','line_0'] for r in scene['relations'])
    assert any(r['kind']=='coincident' and r['objects']==['line_0','triangle_0'] for r in scene['relations'])
    extra=description_assertions(text+' Ein Quadrat berührt ein weiteres Quadrat.')['description_scene']
    assert 'contact' in extra['uncompiled_relations']
