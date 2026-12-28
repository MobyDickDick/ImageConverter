"""Recheck individual AC0813 cases with their standard compatibility donor cohort."""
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
    assert not any(e.tag.rsplit('}',1)[-1] in {'text','image'} for e in ET.fromstring(svg).iter())
    shapes=native_scene_geometry(svg)
    circles=[s for s in shapes if 'circle' in s['kinds']]
    lines=[s for s in shapes if 'line' in s['kinds']]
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
def test_ac0813_large_reconverts_with_exact_vertical_axis(tmp_path,request):
    _check_archive_variant(tmp_path,'AC0813_L',request)


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_ac0813_medium_reconverts_with_exact_vertical_axis(tmp_path,request):
    _check_archive_variant(tmp_path,'AC0813_M',request)


def test_half_turn_rebinds_the_handle_without_weakening_direction_checks():
    import math
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterDescriptionClauses import half_turn_variant_span
    from src.iCCModules.imageCompositeConverterPerceptionReflection import Reflection
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
    index=json.loads((ROOT/ARCHIVE/'index.json').read_text(encoding='utf-8'))
    case=next(c for c in index['cases'] if c['variant']=='AC0813_L')
    claims=description_assertions(case['description'])
    attached=[r for r in claims['description_scene']['relations'] if r['kind']=='attached']
    assert len(attached)==1 and attached[0]['direction']==3*math.pi/2
    svg=('<svg width="25" height="45"><line x1="12.5" y1="0" x2="12.5" y2="18" stroke="gray"/>'
         '<circle cx="12.5" cy="29" r="11" fill="#eee" stroke="gray"/></svg>')
    validate_svg_assertions(svg,claims)
    wrong=svg.replace('x1="12.5" y1="0" x2="12.5" y2="18"','x1="23.5" y1="29" x2="25" y2="29"')
    with pytest.raises(ValueError,match='broken_relations'):
        validate_svg_assertions(wrong,claims)
    negative=case['description'].replace('180° gedreht','nicht 180° gedreht')
    attached=[r for r in description_assertions(negative)['description_scene']['relations'] if r['kind']=='attached']
    assert len(attached)==1 and attached[0]['direction']==math.pi/2
    assert half_turn_variant_span('Text "Geometrische Variante: 180° gedreht"') is None
    assert half_turn_variant_span('Nicht Geometrische Variante: 180° gedreht') is None
    mapping=loadDescriptionMappingImpl(str(ROOT/ARCHIVE/'descriptions.xml'),get_base_name_from_file_fn=getBaseNameFromFileImpl)
    _,params=Reflection(mapping).parseDescription('AC0813','AC0813_L.jpg')
    assert 'SEMANTIC: senkrechter Strich oben vom Kreis' in params['elements']
    assert not any('waagrechter Strich' in e for e in params['elements'])
