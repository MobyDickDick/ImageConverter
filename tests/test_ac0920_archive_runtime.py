"""Fresh single-case archive proof for the small Q disk."""
import json
from xml.etree import ElementTree as ET
import cv2
import pytest
from tools.refresh_satisfactory_archive import ROOT, ARCHIVE, digest
from tools.recheck_satisfactory_archive import recheck
from tools.evaluate_adaptive_catalogue import journal
from tools.evaluate_svg_text_baseline import render_librsvg
from tools.run_plan_b_variations import render
from tools.review_conversion_quality import normalized_mse, DEFAULT_THRESHOLD
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions


def _check_small_q_disk(tmp_path,request,*,budget=4096,variant='AC0920_S'):
    archive=ROOT/ARCHIVE
    index=json.loads((archive/'index.json').read_text(encoding='utf-8'))
    case=next(c for c in index['cases'] if c['variant']==variant)
    hashes=[digest(archive/case[k]) for k in ('image','svg')]
    report=recheck(archive,tmp_path/'conversion',variant=variant,
                   extra_cli_args=('--search-budget',str(budget)))
    assert report['case_count']==report['passed']==1,report
    assert report['reference_access']['blocked_svg_reads']==[]
    conversion=tmp_path/'conversion/semantic-only'
    vectors=[p for folder in ('converted_svgs','converted_svg_failed') for p in (conversion/folder).glob(variant+'.svg')]
    assert len(vectors)==1
    svg=vectors[0].read_text(encoding='utf-8')
    validate_svg_assertions(svg,description_assertions(case['description']))
    elements=list(ET.fromstring(svg).iter())
    assert not any(e.tag.rsplit('}',1)[-1]=='image' for e in elements)
    assert ''.join(''.join(e.itertext()) for e in elements if e.tag.rsplit('}',1)[-1]=='text')=='Q'
    image=cv2.imread(str(archive/case['image']))
    for renderer in (render,render_librsvg):
        assert normalized_mse(image,renderer(svg,image.shape[1],image.shape[0]))[1]<=DEFAULT_THRESHOLD
    assert [digest(archive/case[k]) for k in ('image','svg')]==hashes
    events=journal(conversion/'search/progress.jsonl')
    completed=[e for e in events if e.get('event')=='image_search_context_finished']
    assert completed and completed[-1]['renderings']<=completed[-1]['render_budget']
    request.node.user_properties.extend([
        ('variant',variant),('archive_cases',1),('blocked_reference_reads',0),
        ('renderings',completed[-1]['renderings']),('render_budget',completed[-1]['render_budget']),
        ('full_scene_validations',completed[-1]['full_scene_validations']),
        ('search_stop_reason',completed[-1]['stop_reason']),
    ])
    return svg,completed[-1]


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_small_q_disk_archive_reconverts_without_reference_svg(tmp_path,request):
    _check_small_q_disk(tmp_path,request)


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_small_q_disk_retains_export_renders_at_render_limit(tmp_path,request):
    _check_small_q_disk(tmp_path,request,budget=512)
    events=journal(tmp_path/'conversion/semantic-only/search/progress.jsonl')
    assert any(e.get('event')=='registration_finished' and e.get('stop_reason')=='finalization_reserve' for e in events)
    assert any(e.get('event')=='model_outcome' and e.get('model') in {'semantic_raster_labeled_disk','non_composite_raster_labeled_disk'}
               and e.get('state') in {'passed','draft'} for e in events)
