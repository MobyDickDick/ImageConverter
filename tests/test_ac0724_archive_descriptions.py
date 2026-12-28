"""User-corrected T-labelled square archive cases, checked one CLI case at a time."""
import json
import shutil
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import pytest

from tools.refresh_satisfactory_archive import ROOT, ARCHIVE, digest
from tools.recheck_satisfactory_archive import recheck
from tools.evaluate_adaptive_catalogue import journal
from tools.evaluate_svg_text_baseline import render_librsvg
from tools.run_plan_b_variations import render, measure_quality
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
@pytest.mark.parametrize('variant',['AC0724_1_L','AC0724_1_M','AC0724_1_S'])
def test_corrected_archive_description_reconverts_one_case(tmp_path, variant, request):
    archive=ROOT/ARCHIVE
    index=json.loads((archive/'index.json').read_text(encoding='utf-8'))
    case=next(c for c in index['cases'] if c['variant']==variant)
    description=case['description']
    for source in (archive/'descriptions.xml',
                   ROOT/'artifacts/descriptions/Finale_Wurzelformen_V3.xml',
                   ROOT/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'):
        entry=next(e for e in ET.parse(source).iter('entry') if e.get('key')==variant)
        assert entry.findtext('beschreibung')==description
    claims=description_assertions(description)
    assert claims['labels']==['T']
    assert claims['objects']=={'square':1,'line':1,'text':1}
    assert claims['description_scene']['uncompiled_relations']==[]
    assert any(r['kind']=='axial' and r['objects']==['square_0','line_0']
               for r in claims['description_scene']['relations'])
    snapshot=tmp_path/'archive';snapshot.mkdir()
    selected=dict(case,image=str((archive/case['image']).resolve()),svg=str((archive/case['svg']).resolve()))
    (snapshot/'index.json').write_text(json.dumps(dict(index,case_count=1,cases=[selected])),encoding='utf-8')
    shutil.copyfile(archive/'descriptions.xml',snapshot/'descriptions.xml')
    original_hashes=[digest(archive/case[k]) for k in ('image','svg')]
    report=recheck(snapshot,tmp_path/'conversion')
    assert report['case_count']==report['passed']==1,report
    assert report['reference_access']['blocked_svg_reads']==[]
    conversion=tmp_path/'conversion/semantic-only'
    vectors=[p for folder in ('converted_svgs','converted_svg_failed') for p in (conversion/folder).glob('*.svg')]
    assert len(vectors)==1
    svg=vectors[0].read_text(encoding='utf-8')
    validate_svg_assertions(svg,claims)
    image=cv2.imread(str(archive/case['image']))
    for renderer in (render,render_librsvg):
        assert measure_quality(image,svg,description=description,render_fn=renderer)['satisfactory']
    assert [digest(archive/case[k]) for k in ('image','svg')]==original_hashes
    events=journal(conversion/'search/progress.jsonl')
    completed=[e for e in events if e.get('event')=='image_search_context_finished']
    assert completed and completed[-1]['renderings']<=completed[-1]['render_budget']
    registrations=[e for e in events if e.get('event')=='native_model_registration']
    assert registrations
    request.node.user_properties.extend([
        ('variant',variant),('archive_cases',1),('blocked_reference_reads',0),
        ('renderings',completed[-1]['renderings']),('render_budget',completed[-1]['render_budget']),
        ('native_registration_events',len(registrations)),
    ])


def test_square_axis_claim_keeps_text_independent_and_rejects_offset_handle():
    archive=ROOT/ARCHIVE
    case=next(c for c in json.loads((archive/'index.json').read_text(encoding='utf-8'))['cases'] if c['variant']=='AC0724_1_L')
    claims=description_assertions(case['description'])
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="22">'
         '<rect x="2" y="2" width="16" height="16" fill="#d23"/>'
         '<line x1="18" y1="10" x2="30" y2="10" stroke="gray"/>'
         '<text x="8" y="14" font-size="10">T</text></svg>')
    validate_svg_assertions(svg,claims)
    with pytest.raises(ValueError,match='broken_relations'):
        validate_svg_assertions(svg.replace('y1="10"','y1="11"').replace('y2="10"','y2="11"'),claims)
