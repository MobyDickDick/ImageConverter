"""Isosceles proportions are independent of a surrounding circle's aspect."""
import math
import time
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, geometry
from src.imageConverterDraftSearch import declared_program
from src.imageConverterParameterSpace import active_fields
from src.imageConverterSampleTriangles import fit_triangles


@pytest.mark.parametrize('adjective,expected', [('gleichschenkliges',(True,False)),('gleichseitiges',(False,True))])
def test_triangle_adjectives_have_separate_native_contracts(adjective,expected):
    program=declared_program(f'Ein {adjective} Dreieck.')
    obj=program['objects'][0]
    assert (obj['isosceles'],obj['equilateral']) == expected
    fields=active_fields(program,True)
    assert (3 in fields[0]) == (not expected[1])


@pytest.mark.parametrize('ratio',[.3,.7,1.8,3.])
def test_isosceles_geometry_allows_narrow_and_wide_triangles(ratio):
    program=declared_program('Ein gleichschenkliges Dreieck.')
    values=np.full((1,STRIDE),.5);values[0,2]=.3;values[0,3]=.3*ratio
    points=geometry(program,values,100,100)['triangle_0']['points']
    sides=np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
    assert np.isclose(sides[0],sides[2])
    assert not np.isclose(sides[0],sides[1])


SCENE=('<svg xmlns="http://www.w3.org/2000/svg" width="65" height="50">'
       '<polygon id="triangle_0" points="20,25 10,7.679491924 30,7.679491924" fill="silver" stroke="gray"/>'
       '<polygon id="triangle_1" points="20,25 10,42.320508076 30,42.320508076" fill="silver" stroke="gray"/>'
       '<line x1="20" y1="25" x2="38" y2="25" stroke="gray"/>'
       '<circle cx="48" cy="25" r="10" fill="silver" stroke="gray"/></svg>')


def points(node):
    return np.array([[float(v) for v in pair.split(',')] for pair in node.get('points').split()])


@pytest.mark.parametrize('transformed,reordered',[(False,False),(False,True),(True,True)])
def test_local_fit_changes_equal_sided_start_to_slender_isosceles_pair(transformed,reordered):
    from src.imageConverterTemplateTopology import TemplateTopology
    root=ET.fromstring(SCENE)
    if reordered:
        for node in root.findall('{*}polygon'):
            vertex=points(node)
            node.set('points',' '.join(f'{x},{y}' for x,y in vertex[[1,2,0]]))
    if transformed:
        group=ET.Element('{http://www.w3.org/2000/svg}g',transform='translate(2 1) scale(.9)')
        for child in list(root):
            root.remove(child);group.append(child)
        root.append(group)
    svg=ET.tostring(root,encoding='unicode')
    guard=TemplateTopology(svg,65,50)
    original_circle=ET.tostring(root.find('.//{*}circle'))
    best=[float('inf'),None]
    class Session:
        def reason(self): return None
    def consider(candidate):
        candidate_root=ET.fromstring(candidate)
        loss=0.
        for node in candidate_root.findall('.//{*}polygon'):
            p=points(node)
            tip_index=int(np.argmin(np.linalg.norm(p-[20,25],axis=1)))
            assert np.allclose(p[tip_index],[20,25])
            base=np.delete(p,tip_index,axis=0)
            altitude=np.linalg.norm(p[tip_index]-base.mean(axis=0));width=np.linalg.norm(base[1]-base[0])
            assert np.isclose(np.linalg.norm(p[tip_index]-base[0]),np.linalg.norm(p[tip_index]-base[1]))
            loss+=(altitude-21)**2+(width-12)**2
        assert ET.tostring(candidate_root.find('.//{*}circle')) == original_circle
        assert not guard.error(candidate)
        assert 'data-triangle-fit-index' not in candidate
        if loss<best[0]:best[:]=[loss,candidate]
        return loss
    before=consider(svg)
    assertions=description_assertions('Zwei gleichschenklige Dreiecke. Ein Kreis und eine Linie.')
    fit_triangles(svg,65,50,consider,deadline=time.monotonic()+10,session=Session(),assertions=assertions)
    assert best[0] < before*.05


def test_explicit_equilateral_claim_keeps_three_equal_sides_during_local_fit():
    root=ET.fromstring(SCENE)
    svg=ET.tostring(root,encoding='unicode')
    class Session:
        def reason(self):return None
    count=[]
    def consider(candidate):
        for node in ET.fromstring(candidate).findall('.//{*}polygon'):
            p=points(node);sides=np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1)
            assert np.ptp(sides)<1e-5
        count.append(candidate)
        return float(len(count))
    assertions=description_assertions('Zwei gleichseitige Dreiecke. Ein Kreis und eine Linie.')
    fit_triangles(svg,65,50,consider,deadline=time.monotonic()+10,session=Session(),assertions=assertions)
    assert len(count)>1


def test_reported_wording_does_not_compile_an_equilateral_constraint():
    text=('Links: Zwei spitze gleichschenklige Dreiecke mit Farbverlauf. '
          'Rechts: Kelle gefülltem Kreis und Griff gegen links. '
          'Die Form ist symmetrisch bezüglich einer horizontalern Symmetrieachse.')
    program=declared_program(text)
    triangles=[obj for obj in program['objects'] if obj['kind']=='triangle']
    assert len(triangles)==2
    assert all(obj.get('isosceles') and not obj.get('equilateral') for obj in triangles)


@pytest.mark.parametrize('permutation',[(0,1,2),(1,2,0),(2,0,1)])
def test_general_parameter_import_resolves_equal_sided_apex_from_contacts(permutation):
    from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters
    root=ET.fromstring(SCENE)
    for node in root.findall('{*}polygon'):
        node.set('points',' '.join(f'{x},{y}' for x,y in points(node)[list(permutation)]))
    text='Zwei gleichschenklige Dreiecke mit gemeinsamer Spitze. Ein Kreis und eine Linie.'
    program=declared_program(text)
    values=sample_parameters(program,ET.tostring(root,encoding='unicode'),65,50)
    assert values is not None
    shapes=geometry(program,values,65,50)
    for key in ('triangle_0','triangle_1'):
        assert np.allclose(shapes[key]['points'][0],[20,25],atol=1e-5)


@pytest.mark.parametrize('field',[2,3])
def test_single_free_parameter_edit_preserves_general_relations_and_circle(field):
    from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters,program_svg
    from src.iCCModules.imageCompositeConverterSceneConstraints import anchor
    text='Zwei gleichschenklige Dreiecke mit gemeinsamer Spitze. Ein Kreis und eine Linie.'
    program=declared_program(text)
    values=sample_parameters(program,SCENE,65,50).reshape(-1,STRIDE)
    before=geometry(program,values,65,50)
    index=next(i for i,obj in enumerate(program['objects']) if obj['id']=='triangle_0')
    assert field in active_fields(program,True)[index]
    values[index,field]*=.7
    after=geometry(program,values,65,50)
    assert np.allclose(after['circle_0']['points'],before['circle_0']['points'])
    assert after['circle_0']['size']==before['circle_0']['size']
    assert not np.allclose(after['triangle_0']['points'],before['triangle_0']['points'])
    assert np.allclose(anchor(after['triangle_0'],'apex'),anchor(after['triangle_1'],'apex'))
    validate_svg_assertions(program_svg(program,values,65,50),description_assertions(text))


def test_nearly_equal_editor_vertices_do_not_turn_a_base_corner_into_the_apex():
    from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters
    root=ET.fromstring(SCENE)
    for node in root.findall('{*}polygon'):
        p=points(node);p[1,1]+=.01
        sides=np.linalg.norm(np.roll(p,-1,axis=0)-p,axis=1)
        # This small editor perturbation makes the old shortest-difference
        # heuristic select a base corner rather than the connected vertex.
        assert min(range(3),key=lambda i:abs(sides[i]-sides[(i-1)%3])) != 0
        node.set('points',' '.join(f'{x},{y}' for x,y in p))
    text='Zwei gleichschenklige Dreiecke mit gemeinsamer Spitze. Ein Kreis und eine Linie.'
    program=declared_program(text)
    values=sample_parameters(program,ET.tostring(root,encoding='unicode'),65,50)
    shapes=geometry(program,values,65,50)
    assert np.allclose(shapes['triangle_0']['points'][0],[20,25])
    assert np.allclose(shapes['triangle_1']['points'][0],[20,25])
