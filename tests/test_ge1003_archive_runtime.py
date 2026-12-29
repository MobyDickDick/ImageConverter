"""One fresh archive CLI regression for the described gray-rim checkmark."""
import json
import shutil
from xml.etree import ElementTree as ET

import cv2
import numpy as np
from PIL import ImageColor
import pytest

from tools.refresh_satisfactory_archive import ROOT, ARCHIVE, digest
from tools.recheck_satisfactory_archive import recheck
from tools.evaluate_adaptive_catalogue import journal
from tools.evaluate_svg_text_baseline import render_librsvg
from tools.run_plan_b_variations import render, measure_quality
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_gray_checkmark_archive_reconverts_without_reference_svg(tmp_path,request):
    archive=ROOT/ARCHIVE
    index=json.loads((archive/'index.json').read_text(encoding='utf-8'))
    case=next(c for c in index['cases'] if c['variant']=='GE1003_L')
    snapshot=tmp_path/'archive';snapshot.mkdir()
    selected=dict(case,image=str((archive/case['image']).resolve()),svg=str((archive/case['svg']).resolve()))
    (snapshot/'index.json').write_text(json.dumps(dict(index,case_count=1,cases=[selected])),encoding='utf-8')
    shutil.copyfile(archive/'descriptions.xml',snapshot/'descriptions.xml')
    hashes=[digest(archive/case[k]) for k in ('image','svg')]
    report=recheck(snapshot,tmp_path/'conversion')
    assert report['case_count']==report['passed']==1,report
    assert report['reference_access']['blocked_svg_reads']==[]
    conversion=tmp_path/'conversion/semantic-only'
    vectors=[p for folder in ('converted_svgs','converted_svg_failed') for p in (conversion/folder).glob('*.svg')]
    assert len(vectors)==1
    svg=vectors[0].read_text(encoding='utf-8')
    validate_svg_assertions(svg,description_assertions(case['description']))
    disk=next(e for e in ET.fromstring(svg).iter() if e.tag.rsplit('}',1)[-1] in {'ellipse','circle'})
    rgb=ImageColor.getrgb(disk.get('stroke'))
    assert np.ptp(rgb)<=2 and .04<=np.mean(rgb)/255<=.96
    image=cv2.imread(str(archive/case['image']))
    for renderer in (render,render_librsvg):
        assert measure_quality(image,svg,description=case['description'],render_fn=renderer)['satisfactory']
    assert [digest(archive/case[k]) for k in ('image','svg')]==hashes
    events=journal(conversion/'search/progress.jsonl')
    completed=[e for e in events if e.get('event')=='image_search_context_finished']
    assert completed and completed[-1]['renderings']<=completed[-1]['render_budget']
    registrations=[e for e in events if e.get('event')=='native_model_registration' and e.get('model')=='checkmark_disk']
    assert registrations
    request.node.user_properties.extend([
        ('variant','GE1003_L'),('archive_cases',1),('blocked_reference_reads',0),
        ('rim_channel_spread',int(np.ptp(rgb))),
        ('renderings',completed[-1]['renderings']),('render_budget',completed[-1]['render_budget']),
        ('native_registration_events',len(registrations)),
    ])
