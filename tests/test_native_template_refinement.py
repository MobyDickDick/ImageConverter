"""Prepared regressions for native gradient/frame/band optimization."""
from pathlib import Path
import time
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
import pytest

from src.imageConverterNativeRefinement import native_refinement, fit_native_template, native_refinement_available, native_refinement_priority
from src.iCCModules.imageCompositeConverterRepresentation import path_points


def proposals(svg,width=40,height=80):
    # Each signed action is offered in the first sweep. No search/render runs
    # outside these manually invoked tests.
    first = next((result for turn in range(64)
                  if (result := native_refinement(svg,width,height,turn)) is not None),None)
    assert first is not None
    for turn in range(2*first[1]['actions']):
        result = native_refinement(svg,width,height,turn)
        if result is not None:
            yield result


def by_id(svg,identifier):
    return next(n for n in ET.fromstring(svg).iter() if n.get('id')==identifier)


def gradient_scene():
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">'
            '<defs><linearGradient id="used">'
            '<stop offset="0" stop-color="#888888"/>'
            '<stop offset="30%" stop-color="#eeeeee"/>'
            '<stop offset="45%" stop-color="#eeeeee"/>'
            '<stop offset="100%" stop-color="#aaaaaa"/>'
            '</linearGradient><linearGradient id="unused">'
            '<stop offset="0.2" stop-color="red"/>'
            '<stop offset="0.7" stop-color="blue"/>'
            '</linearGradient></defs>'
            '<rect width="40" height="80" fill="url(#used)"/></svg>')


def test_gradient_plateau_moves_in_pixels_without_changing_width_or_unused_defs():
    svg = gradient_scene()
    edits = [(s,m) for s,m in proposals(svg) if m['operator']=='gradient_offset']
    assert len(edits)==2
    for candidate,_ in edits:
        stops = list(by_id(candidate,'used'))
        positions = [float(n.get('offset').removesuffix('%'))/(100 if n.get('offset').endswith('%') else 1) for n in stops]
        assert positions[0]==0 and positions[-1]==1
        assert positions[2]-positions[1] == pytest.approx(.15)
        assert abs(positions[1]-.3)*40 == pytest.approx(1)
        assert positions == sorted(positions)
        assert ET.tostring(by_id(candidate,'unused')) == ET.tostring(by_id(svg,'unused'))


def test_linked_gradient_edits_the_inherited_stops_and_keeps_the_reference():
    svg = gradient_scene().replace('<rect width=', '<defs><linearGradient id="linked" href="#used"/></defs><rect width=').replace('fill="url(#used)"','fill="url(#linked)"')
    edits = [s for s,m in proposals(svg) if m['operator']=='gradient_offset']
    assert edits
    assert all(by_id(s,'linked').get('href')=='#used' for s in edits)
    assert all(list(by_id(s,'used'))[1].get('offset')!='30%' for s in edits)


def test_gradient_plateau_width_can_change_without_moving_its_center():
    edits = [s for s,m in proposals(gradient_scene()) if m['operator']=='gradient_plateau_width']
    assert len(edits)==2
    for candidate in edits:
        stops = list(by_id(candidate,'used'))
        left,right = (float(stops[i].get('offset')) for i in (1,2))
        assert (left+right)/2 == pytest.approx(.375)
        assert abs((right-left)-.15)*40 == pytest.approx(1)


def test_equal_color_with_different_opacity_is_not_one_plateau():
    svg = gradient_scene().replace('offset="45%"','stop-opacity="0.5" offset="45%"')
    edits = list(proposals(svg))
    assert not any(m['operator']=='gradient_plateau_width' for _,m in edits)
    changed = [list(by_id(s,'used')) for s,m in edits if m['operator']=='gradient_offset']
    assert any(stops[1].get('offset')!='30%' and stops[2].get('offset')=='45%' for stops in changed)
    assert any(stops[1].get('offset')=='30%' and stops[2].get('offset')!='45%' for stops in changed)


@pytest.mark.parametrize('units,scale',[(40,1.),(10,4.)])
def test_duplicate_frame_width_and_inset_are_coupled_in_display_pixels(units,scale):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80" viewBox="0 0 {units} {units*2}">'
           '<g stroke="gray"><rect id="back" x="1" y="2" width="6" height="12" stroke-width="1" fill="silver"/>'
           '<g><rect id="front" x="1" y="2" width="6" height="12" stroke-width="1" fill="none"/></g></g></svg>')
    for candidate,info in proposals(svg):
        if info['operator'] not in {'frame_width','frame_inset_x'}:
            continue
        back,front = by_id(candidate,'back'),by_id(candidate,'front')
        if info['operator']=='frame_width':
            assert back.get('stroke-width') == front.get('stroke-width')
            assert abs(float(back.get('stroke-width'))-1)*scale == pytest.approx(1)
        else:
            assert back.get('x')==front.get('x')
            assert back.get('width')==front.get('width')
            assert abs(float(back.get('x'))-1)*scale == pytest.approx(1)
            assert float(back.get('x'))+float(back.get('width'))/2 == pytest.approx(4)


def test_overlapping_solid_panels_are_not_edited_as_one_frame():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">'
           '<rect id="a" x="5" y="5" width="20" height="60" fill="silver" stroke="gray" stroke-width="2"/>'
           '<rect id="b" x="5.2" y="5" width="20" height="60" fill="white" stroke="gray" stroke-width="2"/></svg>')
    edits = [s for s,m in proposals(svg) if m['operator']=='frame_width']
    assert edits
    assert all(sum(by_id(s,i).get('stroke-width')!='2' for i in ('a','b'))==1 for s in edits)


def test_reflected_frame_copy_moves_in_the_same_display_direction():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">'
           '<rect id="back" x="5" y="5" width="20" height="60" fill="silver" stroke="gray"/>'
           '<g transform="translate(30 0) scale(-1 1)"><rect id="front" x="5" y="5" width="20" height="60" fill="none" stroke="gray"/></g></svg>')
    edits = [s for s,m in proposals(svg) if m['operator']=='frame_shift_x']
    assert len(edits)==2
    for candidate in edits:
        back,front = by_id(candidate,'back'),by_id(candidate,'front')
        assert float(back.get('x'))+10 == pytest.approx(30-float(front.get('x'))-10)
        assert abs(float(back.get('x'))-5)==pytest.approx(1)


def test_anisotropic_frame_width_step_is_bounded_by_one_pixel():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80" viewBox="0 0 10 10" preserveAspectRatio="none">'
           '<rect id="frame" x="1" y="1" width="8" height="8" fill="silver" stroke="gray" stroke-width="2"/></svg>')
    edits = [s for s,m in proposals(svg) if m['operator']=='frame_width']
    assert len(edits)==2
    for candidate in edits:
        assert abs(float(by_id(candidate,'frame').get('stroke-width'))-2)*8 == pytest.approx(1)


@pytest.mark.parametrize('content',[
    '<circle cx="20" cy="40" r="10" fill="silver" stroke="gray"/>',
    '<path d="M 8 0 L 12 0 L 2 10 L -2 10 Z" fill="gray" stroke="black"/>',
    '<g marker-mid="url(#marker)"><path d="M 8 0 L 12 0 L 2 10 L -2 10 Z" fill="gray"/></g>',
    '<g data-svg-component="donor"><rect x="5" y="5" width="20" height="60" fill="silver" stroke="gray"/></g>',
    '<g opacity="0"><rect x="5" y="5" width="20" height="60" fill="silver" stroke="gray"/></g>',
])
def test_unsupported_motifs_and_marker_or_stroked_bands_reserve_no_phase(content):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">{content}</svg>'
    assert not native_refinement_available(svg,40,80)


@pytest.mark.parametrize('scale',[1.,4.])
def test_diagonal_band_width_moves_both_sides_but_keeps_clipping_caps(scale):
    # Intersect x+y between 8 and 12 with fixed horizontal caps y=0 and y=10.
    vertices = np.array([[8.,0.],[12.,0.],[2.,10.],[-2.,10.]])/scale
    data = 'M '+' L '.join(f'{x},{y}' for x,y in vertices)+' Z'
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10">'
           f'<g transform="scale({scale})"><path id="band" d="{data}" fill="gray"/></g></svg>')
    edits = [s for s,m in proposals(svg,20,10) if m['operator']=='band_width']
    assert len(edits)==2
    for candidate in edits:
        points = path_points(by_id(candidate,'band'))[0][0]*scale
        assert set(np.round(points[:,1],8))=={0.,10.}
        normal = np.array([1.,1.])/np.sqrt(2)
        across = points@normal
        assert abs(np.ptp(across)-4/np.sqrt(2)) == pytest.approx(1)
        assert (across.min()+across.max())/2 == pytest.approx(10/np.sqrt(2))
        assert len(points)==4


def test_imported_transformed_template_offers_all_three_families():
    fixture = Path(__file__).parent/'fixtures/symbol_construction/template.svg'
    svg = fixture.read_text(encoding='utf-8')
    kinds = {m['operator'] for _,m in proposals(svg)}
    assert {'gradient_offset','gradient_paint','frame_width','frame_paint','band_width','band_shift','band_tilt'} <= kinds


def test_reported_template_is_scheduled_before_draft_without_catalogue_identity():
    from src.imageConverterSample import prepare_sample
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg
    fixture = Path(__file__).parent/'fixtures/symbol_construction/template.svg'
    svg = contain_svg(prepare_sample(fixture.read_bytes(),40,80),40,80)
    assert native_refinement_priority(svg,40,80)
    root = ET.fromstring(svg)
    for node in root.iter():
        if node.tag.rsplit('}',1)[-1] in {'rect','path','polygon','g'}:
            node.attrib.pop('id',None)
    # The template has no filename or catalogue metadata in this API. Changing
    # editor IDs on drawing objects must not alter scheduling eligibility.
    assert native_refinement_priority(ET.tostring(root,encoding='unicode'),40,80)


@pytest.mark.parametrize('extra',[
    '<circle cx="20" cy="40" r="4" fill="gray"/>',
    '<polygon points="10,10 20,10 15,20" fill="gray"/>',
    '<path d="M 1 1 C 10 30 20 0 30 30 Z" fill="gray"/>',
    '<text x="10" y="20">A</text>',
])
def test_mixed_motifs_keep_their_existing_search_priority(extra):
    fixture = Path(__file__).parent/'fixtures/symbol_construction/template.svg'
    root = ET.fromstring(fixture.read_text(encoding='utf-8'))
    root.append(ET.fromstring(extra))
    assert not native_refinement_priority(ET.tostring(root,encoding='unicode'),40,80)


def test_reported_template_allows_construction_edits_through_existing_gates():
    from PIL import Image
    from src.imageConverterSample import prepare_sample
    from src.imageConverterDraftSearch import declared_program, constrain_search_proposal
    from src.imageConverterTemplateTopology import TemplateTopology
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
    from src.iCCModules.imageCompositeConverterLineEvidence import UnresolvedTemplateLines
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    description = ('Stehendes Rechteck mit grauem Rand, dunkelgraue Diagonale von oben rechts '
                   'nach unten links, "+" oben links. Das "+"-Zeichen besteht aus zwei '
                   'senkrecht abgeschnittenen Linien. Der graue Rand wird dupliziert. '
                   'Die Diagonale wird unter den grauen Rand gezogen und am Rand abgeschnitten.')
    fixture = Path(__file__).parent/'fixtures/symbol_construction'
    svg = contain_svg(prepare_sample((fixture/'template.svg').read_bytes(),40,80),40,80)
    with Image.open(fixture/'source.png') as image:
        source = np.asarray(image.convert('RGB'))
    assertions = description_assertions(description)
    program = declared_program(description)
    guard = TemplateTopology(svg,40,80)
    unresolved = UnresolvedTemplateLines(source,svg)
    validate_svg_assertions(svg,assertions)
    accepted = set()
    first = native_refinement(svg,40,80,0)
    for turn in range(8*first[1]['actions']):
        proposal = native_refinement(svg,40,80,turn)
        if proposal is None:
            continue
        candidate,info = proposal
        try:
            validate_svg_assertions(candidate,assertions)
            validate_known_geometry(candidate,assertions)
            constrained,repaired = constrain_search_proposal(candidate,program,assertions,40,80)
        except ValueError:
            continue
        if (repaired is None and not guard.error(candidate) and not unresolved.error(candidate)
                and not guard.error(constrained) and not unresolved.error(constrained)):
            accepted.add(info['operator'])
        if {'gradient_offset','frame_width','band_width'} <= accepted:
            break
    assert {'gradient_offset','frame_width','band_width'} <= accepted


def test_gradient_refinement_improves_rendered_pixels_without_rebuilding_scene():
    from src.imageConverterSample import render_svg
    svg = gradient_scene()
    target_svg = svg.replace('30%','35%').replace('45%','50%')
    target = render_svg(target_svg,40,80).astype(float)
    observed = []
    def consider(candidate):
        pixels = render_svg(candidate,40,80)
        if pixels is None:
            return None
        error = float(np.square(pixels.astype(float)-target).mean())
        observed.append((error,candidate))
        return error
    report = fit_native_template(svg,40,80,consider,deadline=time.monotonic()+60,
                                session=SimpleNamespace(reason=lambda:None))
    assert report['accepted']>0
    assert min(loss for loss,_ in observed) < observed[0][0]*.7
    best = min(observed,key=lambda item:item[0])[1]
    assert len(list(ET.fromstring(best).iter()))==len(list(ET.fromstring(svg).iter()))
    assert by_id(best,'unused').attrib==by_id(svg,'unused').attrib
