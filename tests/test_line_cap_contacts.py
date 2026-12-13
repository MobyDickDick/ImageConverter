"""Prepared geometric checks; no renderer, conversion or benchmark required."""
from pathlib import Path

import pytest

from src.imageConverterTemplateTopology import TemplateTopology


def scene(start, cap='butt', transform=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80">'
            f'<g transform="{transform}" stroke-linecap="{cap}">'
            '<rect x="5" y="5" width="20" height="20" fill="none" stroke="gray" stroke-width="1"/>'
            f'<line x1="15" y1="{start}" x2="15" y2="40" stroke="gray" stroke-width="4"/>'
            '</g></svg>')


@pytest.mark.parametrize('transform', ['', 'translate(4 2) rotate(31) scale(1.2 .8)',
                                        'matrix(1 .2 .4 1 3 2)'])
@pytest.mark.parametrize('cap,detached', [('butt',True),('square',False),('round',False)])
def test_contact_uses_actual_cap_extent_under_shared_transforms(transform,cap,detached):
    guard=TemplateTopology(scene(25,cap,transform),80,80)
    assert guard.shapes is not None
    assert bool(guard.error(scene(26.5,cap,transform))) is detached


def test_butt_endpoint_can_still_touch_the_parent_stroke():
    assert not TemplateTopology(scene(25),80,80).error(scene(25.2))


def test_reported_saved_geometry_cannot_replace_connected_reference():
    folder=Path(__file__).parent/'fixtures/butt_cap_contact'
    guard=TemplateTopology((folder/'reference.svg').read_text(encoding='utf-8'),30,40)
    assert guard.shapes is not None
    assert guard.error((folder/'detached.svg').read_text(encoding='utf-8'))


@pytest.mark.parametrize('transform',['','translate(3 2) rotate(17) scale(.8 1.2)'])
def test_outer_edges_cannot_tilt_even_when_all_contacts_survive(transform):
    def assembly(skew):
        left='2,2 2,18 15,10' if not skew else '3,2 1,18 15,10'
        right='28,2 28,18 15,10' if not skew else '27,2 29,18 15,10'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="80" height="80">'
                f'<g transform="{transform}"><polygon points="{left}"/>'
                f'<polygon points="{right}"/>'
                '<line x1="15" y1="10" x2="15" y2="30" stroke="gray"/></g></svg>')
    guard=TemplateTopology(assembly(False),80,80)
    assert not guard.error(assembly(False))
    assert guard.error(assembly(True))


def test_misspelled_triangle_attribute_is_preserved_as_a_shape_obligation():
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,normalize_description
    scene=description_assertions('Zwei gleichschnkliche Dreiecke, deren Spitzen sich berühren.')['description_scene']
    triangles=[o for o in scene['objects'] if o['kind']=='triangle']
    assert len(triangles)==2
    assert all(o['isosceles'] for o in triangles)
    assert normalize_description('Beschriftung "gleichschnkliche".').count('"gleichschnkliche"')==1
