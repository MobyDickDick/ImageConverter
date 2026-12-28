"""Fresh single-case proof for the medium Q disk with a lower handle."""
import numpy as np
import pytest
from test_ac0920_archive_runtime import _check_small_q_disk
from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry


@pytest.mark.per_test_timeout(240, fail_on_timeout=True)
def test_medium_q_disk_archive_reconverts_with_one_centered_bottom_handle(tmp_path,request):
    svg,completed=_check_small_q_disk(tmp_path,request,variant='AC0921_M')
    shapes=native_scene_geometry(svg,ignore_canvas_background=True)
    disks=[s for s in shapes if 'circle' in s['kinds']]
    handles=[dict(s,points=s['line_points']) if 'line_points' in s else s
             for s in shapes if 'line' in s['kinds'] or 'line_points' in s]
    assert len(disks)==len(handles)==1
    disk,handle=disks[0],handles[0]
    offset=float(np.max(np.abs(handle['points'][:,0]-disk['center'][0])))
    assert offset<=.01
    assert handle['points'][:,1].max()>disk['center'][1]+disk['radius']
    assert handle['points'][:,1].mean()>disk['center'][1]
    request.node.user_properties.extend([('handle_side','bottom'),('axis_error_pixels',offset)])
