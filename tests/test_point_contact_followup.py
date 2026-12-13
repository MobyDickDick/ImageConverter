import json

import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations
from tools.explain_conversion_job import explain


@pytest.mark.parametrize('gap,valid', [(0, True), (1, False)])
def test_triangles_touching_at_one_point_are_compiled_and_checked(gap, valid):
    scene = description_assertions(
        'Zwei gleichseitige Dreiecke, welche sich an einem Punkt berühren.'
    )['description_scene']
    assert 'contact' not in scene['uncompiled_relations']
    assert any(r['kind']=='coincident' for r in scene['relations'])
    x=10+gap
    svg=(f'<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30">'
         '<polygon points="10,10 0,10 5,1.339745962"/>'
         f'<polygon points="{x},10 {x+10},10 {x+5},18.660254038"/></svg>')
    if valid:
        validate_scene_relations(svg,scene)
    else:
        with pytest.raises(ValueError):
            validate_scene_relations(svg,scene)


def test_saved_job_explanation_reports_missing_evidence_without_guessing(tmp_path):
    (tmp_path/'job.json').write_text(json.dumps(dict(id='example',search_seed=17)))
    (tmp_path/'sample.svg').write_text('<svg/>')
    (tmp_path/'result.svg').write_text('<svg/>')
    report=explain(tmp_path)
    assert report['result_matches']==['sample.svg']
    assert report['files']['live-preview.svg'] is None
    assert report['phases']==[]
    assert report['limitations']


def test_negated_point_contact_does_not_create_a_connection():
    scene=description_assertions(
        'Zwei gleichseitige Dreiecke, welche sich nicht an einem Punkt berühren.'
    )['description_scene']
    assert not any(r['kind']=='coincident' for r in scene['relations'])


def test_point_contact_keeps_the_other_required_shapes():
    scene=description_assertions(
        'Oben: zwei Gleichseitige Dreiecke, welche sich an einem Punkt berühren. '
        'Unten Quadrat, dessen Diagonale dunkelgrau gezeichnet sind. '
        'Das Quadrat ist als Kelle gezeichnet. Der Griff geht senkrecht nach oben.'
    )['description_scene']
    assert scene['inventory']==dict(triangle=2,square=1,line=1)
    assert 'contact' not in scene['uncompiled_relations']
