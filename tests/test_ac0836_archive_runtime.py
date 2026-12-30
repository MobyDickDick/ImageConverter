"""Individual standard-mode VOC disk regressions with one lower handle."""
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from tools.refresh_satisfactory_archive import ROOT, ARCHIVE, digest
from tools.recheck_satisfactory_archive import recheck
from tools.evaluate_adaptive_catalogue import journal
from tools.evaluate_svg_text_baseline import render_librsvg
from tools.run_plan_b_variations import render
from tools.review_conversion_quality import normalized_mse, DEFAULT_THRESHOLD
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry


def _check_archive_variant(tmp_path,variant,request):
    archive=ROOT/ARCHIVE
    index=json.loads((archive/'index.json').read_text(encoding='utf-8'))
    case=next(c for c in index['cases'] if c['variant']==variant)
    cohort=[c for c in index['cases'] if c['execution_mode']=='standard']
    hashes=[digest(archive/case[k]) for k in ('image','svg')]
    report=recheck(archive,tmp_path/'conversion',variant=variant)
    assert report['case_count']==report['passed']==1,report
    inputs=tmp_path/'conversion/standard-inputs'
    # The CLI moves its one processed input into its outcome subdirectory.
    assert {Path(c['image']).name for c in cohort if c['variant']!=variant} <= {p.name for p in inputs.iterdir() if p.is_file()}
    conversion=tmp_path/'conversion/standard'
    vectors=[p for folder in ('converted_svgs','converted_svg_failed') for p in (conversion/folder).glob('*.svg')]
    assert len(vectors)==1 and vectors[0].stem==variant
    svg=vectors[0].read_text(encoding='utf-8')
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    claims=description_assertions(case['description'])
    assert claims['objects']=={'circle':1,'line':1,'text':1}
    assert claims['labels']==['VOC']
    validate_svg_assertions(svg,claims)
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    mapping=loadDescriptionMappingImpl(str(archive/'descriptions.xml'),get_base_name_from_file_fn=getBaseNameFromFileImpl)
    _,params=Reflection(mapping).parseDescription(getBaseNameFromFileImpl(variant),variant+'.jpg')
    inherited=params['language_assertions']
    assert any(c.get('kind')=='circle' and c.get('stroke_family')=='gray' for c in inherited.get('scoped_paint',[]))
    validate_svg_assertions(svg,inherited)
    assert not any(e.tag.rsplit('}',1)[-1]=='image' for e in ET.fromstring(svg).iter())
    shapes=native_scene_geometry(svg,ignore_canvas_background=True)
    circles=[s for s in shapes if 'circle' in s['kinds']]
    lines=[dict(s,points=s['line_points']) if 'line_points' in s else s
           for s in shapes if 'line' in s['kinds'] or 'line_points' in s]
    assert len(circles)==len(lines)==1
    offset=float(np.max(np.abs(lines[0]['points'][:,0]-circles[0]['center'][0])))
    assert offset<=.01
    image=cv2.imread(str(archive/case['image']))
    for renderer in (render,render_librsvg):
        mse=normalized_mse(image,renderer(svg,image.shape[1],image.shape[0]))[1]
        assert np.isfinite(mse) and mse<=DEFAULT_THRESHOLD
    assert [digest(archive/case[k]) for k in ('image','svg')]==hashes
    events=journal(conversion/'search/progress.jsonl')
    completed=[e for e in events if e.get('event')=='image_search_context_finished']
    assert len(completed)==1
    assert completed[0]['renderings']<=completed[0]['render_budget']
    assert completed[0]['satisfactory'] and completed[0]['full_scene_validations']>0
    request.node.user_properties.extend([
        ('variant',variant),('archive_cases',1),('donor_images',len(cohort)),
        ('axis_error_pixels',offset),('renderings',completed[0]['renderings']),
        ('render_budget',completed[0]['render_budget']),
        ('full_scene_validations',completed[0]['full_scene_validations']),
        ('search_stop_reason',completed[0]['stop_reason']),
    ])


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_ac0836_large_reconverts_with_one_centered_bottom_handle(tmp_path,request):
    _check_archive_variant(tmp_path,'AC0836_L',request)


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_ac0836_small_reconverts_with_one_centered_bottom_handle(tmp_path,request):
    _check_archive_variant(tmp_path,'AC0836_S',request)


def test_explicit_vertical_grip_suppresses_only_the_horizontal_fallback():
    from src.iCCModules.imageCompositeConverterSemantic import (
        _description_expects_bottom_circle_connector as bottom,
        _description_expects_top_circle_connector as top,
        apply_semantic_badge_family_rules,
    )
    positive='Ein Kreis mit senkrechtem Griff nach unten.'
    assert bottom(positive) and not top(positive)
    assert not bottom('Ein Kreis ohne senkrechten Griff nach unten.')
    assert not bottom('Ein Kreis mit Text "senkrechter Griff nach unten".')
    rotated=positive+' Geometrische Variante: 180° gedreht.'
    assert top(rotated) and not bottom(rotated)
    params={'elements':[]}
    assert apply_semantic_badge_family_rules(base_upper='AC0836',symbol_upper='AC0836',desc=positive.lower(),params=params)
    assert 'SEMANTIC: senkrechter Strich hinter dem Kreis' in params['elements']
    assert not any('waagrechter Strich' in e for e in params['elements'])
