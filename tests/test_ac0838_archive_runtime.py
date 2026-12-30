"""One standard archive case for the opposite-pose VOC badge."""
from xml.etree import ElementTree as ET
import pytest
from test_ac0836_archive_runtime import _check_archive_variant
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_ac0838_medium_reconverts_with_one_centered_top_handle(tmp_path,request):
    _check_archive_variant(tmp_path,'AC0838_M',request)
    conversion=tmp_path/'conversion/standard'
    vectors=[p for folder in ('converted_svgs','converted_svg_failed') for p in (conversion/folder).glob('*.svg')]
    svg=vectors[0].read_text(encoding='utf-8')
    shapes=native_scene_geometry(svg,ignore_canvas_background=True)
    disk=next(s for s in shapes if 'circle' in s['kinds'])
    handle=next(dict(s,points=s['line_points']) if 'line_points' in s else s
                for s in shapes if 'line' in s['kinds'] or 'line_points' in s)
    assert handle['points'][:,1].min()<disk['center'][1]-disk['radius']
    assert handle['points'][:,1].mean()<disk['center'][1]
    assert ''.join(''.join(e.itertext()) for e in ET.fromstring(svg).iter() if e.tag.rsplit('}',1)[-1]=='text')=='VOC'
    request.node.user_properties.append(('handle_side','top'))
