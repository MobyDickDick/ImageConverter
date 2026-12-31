"""Actions evidence: actual variants, selection, unseen geometry and original GUI."""
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src import imageConverterGui as gui
from src.imageConverterDraftSearch import search
from src.imageConverterSample import render_svg
from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, draft_assertions, validate_svg_assertions,
)
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, scene_program, program_svg
from src.iCCModules.imageCompositeConverterPrimitiveEvolution import evolve_primitives
from src.iCCModules.imageCompositeConverterSymmetricCircleLines import symmetric_circle_lines_spec
from tools.evaluate_svg_text_baseline import render_librsvg

ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION = ('Grauer Kreis und hellgraue Kreisfläche. Weiter: Zwei graue Linien, '
               'welche den Rand berühren. die grauen Linien sind symmetrisch zur '
               'horizontalen Symmetrielinie des Kreises. Die Abstände der beiden Linien '
               'sind links kleiner als rechts.')


def render(svg,w,h):
    return render_svg(svg,w,h)[:,:,::-1].copy()


def test_original_description_is_compiled_without_dropping_relations():
    for folder in ('descriptions','images_to_convert'):
        actual = next(e.get('beschreibung') for e in ET.parse(
            ROOT/'artifacts'/folder/'Finale_Wurzelformen_V3.xml').iter('bild') if e.text=='AC0204.jpg')
        assert actual==DESCRIPTION
    assertions = description_assertions(DESCRIPTION)
    assert assertions['objects']==dict(circle=1,line=2)
    assert assertions['symmetric_circle_lines']==dict(axis='horizontal',touches_rim=True,narrower='links')
    assert scene_program(DESCRIPTION)['symmetric_circle_lines']==assertions['symmetric_circle_lines']


@pytest.mark.parametrize('extra',[' Noch ein Quadrat.',' Ohne Linien.',' Mit Text "X".'])
def test_additional_claims_do_not_enter_a_closed_constraint_model(extra):
    assert symmetric_circle_lines_spec(DESCRIPTION+extra) is None
    assert scene_program(DESCRIPTION+extra) is None


@pytest.mark.parametrize('axis,near,far', [('horizontalen','links','rechts'),
    ('horizontalen','rechts','links'),('vertikalen','oben','unten'),('vertikalen','unten','oben')])
def test_unseen_variants_preserve_constraints_for_both_axes(axis,near,far):
    description = DESCRIPTION.replace('horizontalen',axis).replace('links kleiner als rechts',f'{near} kleiner als {far}')
    program = scene_program(description); rng=np.random.default_rng(743)
    rendered=[]
    for _ in range(40):
        p=rng.uniform(.1,.9,(3,STRIDE)); p[0,2:4]=[.6,.4]; p[0,:2]=.5; p[:,5]=.12
        svg=program_svg(program,p,80,120)
        validate_svg_assertions(svg,description_assertions(description))
        rendered.append(render(svg,80,120).tobytes())
    assert len(set(rendered))>35


@pytest.mark.parametrize('fault',['detached','symmetry','gap'])
def test_rejects_geometric_contradictions_including_drafts(fault):
    p=np.full((3,STRIDE),.5); p[0,2:4]=.7; p[:,5]=.2
    svg=program_svg(scene_program(DESCRIPTION),p,80,80)
    root=ET.fromstring(svg); lines=root.findall('{*}line')
    if fault=='detached':
        lines[0].set('x1',str(float(lines[0].get('x1'))+2))
    elif fault=='symmetry':
        lines[1].set('y2',str(float(lines[1].get('y2'))+2))
    else:
        for line in lines:
            for key in ('x1','x2'):
                line.set(key,str(80-float(line.get(key))))
    broken=ET.tostring(root,encoding='unicode')
    for assertions in (description_assertions(DESCRIPTION),draft_assertions(description_assertions(DESCRIPTION))):
        with pytest.raises(ValueError,match='symmetric_circle_lines'):
            validate_svg_assertions(broken,assertions)


def write_result(folder,image,svg,report):
    folder.mkdir(parents=True,exist_ok=True)
    h,w=image.shape[:2]
    independent=render_librsvg(svg,w,h)
    quality=pixel_quality(image,independent)
    (folder/'result.svg').write_text(svg,encoding='utf-8')
    (folder/'report.json').write_text(json.dumps(dict(search=report,independent=quality),indent=2),encoding='utf-8')
    cv2.imwrite(str(folder/'comparison.png'),cv2.resize(np.concatenate(
        [image,independent,cv2.absdiff(image,independent)],axis=1),None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST))
    if not quality['passed'] and quality['normalized_mse']<.0005 and quality['edge_alignment']>.90:
        # Diagnose the residual threshold/paint limitation without changing
        # acceptance or substituting these probes for the search's result.
        root=ET.fromstring(svg); circle=root.find('.//{*}circle')
        probes=[]
        if circle is not None:
            for shade in range(180,256):
                circle.set('fill',f'#{shade:02x}{shade:02x}{shade:02x}')
                candidate=ET.tostring(root,encoding='unicode')
                measured=pixel_quality(image,render(candidate,w,h))
                probes.append(dict(shade=shade,quality=measured))
            best=max(probes,key=lambda row:row['quality']['foreground_iou'])
            shade=best['shade']; circle.set('fill',f'#{shade:02x}{shade:02x}{shade:02x}')
            best_svg=ET.tostring(root,encoding='unicode')
            (folder/'paint-probe-best.svg').write_text(best_svg,encoding='utf-8')
            independent_probe=pixel_quality(image,render_librsvg(best_svg,w,h))
            (folder/'paint-probes.json').write_text(json.dumps(dict(probes=probes,
                best=best,independent_best=independent_probe),indent=2),encoding='utf-8')
    return quality


@pytest.mark.parametrize('seed',[17,43])
@pytest.mark.per_test_timeout(65,fail_on_timeout=True)
def test_original_general_search_varies_and_optimizes_without_a_template(tmp_path,seed):
    image=cv2.imread(str(ROOT/'artifacts/images_to_convert/AC0204.jpg')); observed=[]
    report=search(image,DESCRIPTION,seed=seed,deadline=time.time()+35,
                  consider=lambda svg,q: observed.append((svg,q)),progress=lambda _: None)
    assert observed
    quality=write_result(tmp_path,image,observed[-1][0],report)
    history=report['improvement_history']
    assert report['distinct_rasters']>25 and report['distinct_geometries']>25,report
    assert report['strategies']['free']['evaluations']>0 and report['strategies']['local']['evaluations']>0
    assert report['optimization_improvements']>2
    assert len(history)>2 and any(h['strategy']=='local' for h in history[1:]),report
    assert all(h['previous_rank'] is None or tuple(h['rank'])<tuple(h['previous_rank']) for h in history)
    assert history[-1]['rank']<history[0]['rank']
    validate_svg_assertions(observed[-1][0],description_assertions(DESCRIPTION))
    assert observed[-1][1]['passed'] and quality['passed'],quality


def test_population_logs_real_geometry_variation_and_selection(tmp_path):
    image=cv2.imread(str(ROOT/'artifacts/images_to_convert/AC0204.jpg'))
    result=evolve_primitives(image,DESCRIPTION,render,seed=17,directory=tmp_path/'memory',
                             seconds=20,max_evaluations=240)
    folder=Path(result['search_report']['checkpoint'])
    rows=[json.loads(line) for line in (folder/'candidates.jsonl').read_text().splitlines()]
    assert len(rows)>100 and len({r['geometry'] for r in rows})>50
    assert all(r['valid'] for r in rows)
    assert len({r['operator'] for r in rows})>=4
    gains=[r for r in rows if r['improved']]
    assert len(gains)>2 and gains[-1]['score']<gains[0]['score']
    validate_svg_assertions(result['svg'],description_assertions(DESCRIPTION))
    write_result(tmp_path,image,result['svg'],result['search_report'])
    # This bounded cold population probe proves variation and improvement,
    # without declaring a non-passing fit an accepted conversion.
    assert result['quality']['passed']==result['search_report']['quality']['passed']


@pytest.mark.parametrize('axis,size,near,far', [('horizontalen',64,'rechts','links'),
                                              ('vertikalen',96,'oben','unten')])
@pytest.mark.per_test_timeout(50,fail_on_timeout=True)
def test_optimization_transfers_to_independent_geometry(tmp_path,axis,size,near,far):
    # Hand-built geometry, rendered by librsvg. Neither a catalog image nor
    # program_svg supplies the target or any fitted parameter to the search.
    center=np.array([size*.47,size*.52]); radius=size*.36; rim=size*.021
    direction=np.array([1.,-.31]); direction/=np.linalg.norm(direction)
    normal=np.array([direction[1],-direction[0]])
    closest=normal*(radius-rim/2)*.42
    distance=np.sqrt((radius-rim/2)**2-closest@closest)
    points=np.array([closest-distance*direction,closest+distance*direction])
    if near=='rechts':
        points[:,0]*=-1
    if axis=='vertikalen':
        points=points[:,::-1]
    second=points.copy(); second[:,1 if axis=='horizontalen' else 0]*=-1
    lines=''.join(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#747474" '
                  f'stroke-width="{size*.018}"/>' for a,b in (points+center,second+center))
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}">'
         f'<rect width="{size}" height="{size}" fill="#fafafa"/>'
         f'<circle cx="{center[0]}" cy="{center[1]}" r="{radius}" fill="#dedede" '
         f'stroke="#969696" stroke-width="{rim}"/>{lines}</svg>')
    description=DESCRIPTION.replace('horizontalen',axis).replace('links kleiner als rechts',f'{near} kleiner als {far}')
    validate_svg_assertions(svg,description_assertions(description))
    image=render_librsvg(svg,size,size); observed=[]
    report=search(image,description,seed=83,deadline=time.time()+25,
                  consider=lambda candidate,q: observed.append((candidate,q)),progress=lambda _: None)
    assert observed
    quality=write_result(tmp_path,image,observed[-1][0],report)
    validate_svg_assertions(observed[-1][0],description_assertions(description))
    assert observed[-1][1]['passed'] and quality['passed'],quality


@pytest.mark.per_test_timeout(75,fail_on_timeout=True)
def test_anonymous_original_through_real_gui_worker(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda: {})
    monkeypatch.setitem(gui.PROFILES,'quick',(5,45))
    jobs=gui.Jobs(tmp_path/'jobs'); jobs.project_directory=tmp_path/'project'
    try:
        uploaded=jobs.upload('anonymous.jpg',(ROOT/'artifacts/images_to_convert/AC0204.jpg').read_bytes())
        jobs.start(uploaded['id'],DESCRIPTION,'quick',seed=17,use_current_svg=False)
        jobs.threads[-1].join(65)
        result=jobs.snapshot(uploaded['id'])
        (tmp_path/'job.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        assert result['status']=='done' and result['result'],result
        svg=jobs.export_file(uploaded['id']).read_text(encoding='utf-8')
        validate_svg_assertions(svg,description_assertions(DESCRIPTION))
        image=cv2.imread(str(ROOT/'artifacts/images_to_convert/AC0204.jpg'))
        quality=write_result(tmp_path,image,svg,result)
        assert quality['passed'],quality
        if result.get('geometric_draft'):
            assert result['quality']=='warning' and not result.get('description_error'),result
        else:
            from tests.export_assertions import assert_measured_export
            assert_measured_export(result)
    finally:
        jobs.close()
