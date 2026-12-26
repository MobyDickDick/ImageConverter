"""Equivalent opaque cross encodings retain their four-arm topology."""
import pytest
from src.imageConverterTemplateTopology import TemplateTopology

UNION = '<path d="M 10 27 L 27 27 L 27 10 L 33 10 L 33 27 L 50 27 L 50 33 L 33 33 L 33 50 L 27 50 L 27 33 L 10 33 Z" fill="gray"/>'
BANDS = '<rect x="10" y="27" width="40" height="6" fill="gray"/><rect x="27" y="10" width="6" height="40" fill="gray"/>'


def scene(parts, transform=''):
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="90" height="90" viewBox="0 0 90 90">'
            f'<g transform="{transform}">{parts}</g></svg>')


@pytest.mark.parametrize('transform',['','translate(8 3) rotate(23 30 30) scale(.9 1.1)'])
def test_opaque_cross_union_accepts_independent_crossing_rectangles(transform):
    guard = TemplateTopology(scene(UNION,transform),90,90)
    assert guard.shapes is not None and len(guard.shapes)==2
    assert guard.cross_pairs == {(0,1)}
    assert not guard.error(scene(BANDS,transform))


@pytest.mark.parametrize('parts',[
    '<rect x="10" y="27" width="40" height="6" fill="gray"/>',
    BANDS.replace('x="27" y="10"','x="55" y="10"'),
    '<rect x="10" y="27" width="40" height="6" fill="gray"/><rect x="10" y="33" width="40" height="6" fill="gray"/>',
    BANDS.replace('height="40"','height="17"'),
])
def test_cross_union_rejects_missing_separated_parallel_or_three_arm_replacement(parts):
    assert TemplateTopology(scene(UNION),90,90).error(scene(parts))


@pytest.mark.parametrize('union,count',[
    (UNION.replace('fill="gray"','fill="gray" fill-opacity=".5"'),1),
    (UNION.replace(' Z',' Z M 28 28 L 32 28 L 32 32 L 28 32 Z'),2),
])
def test_transparent_or_multiple_contour_cross_is_not_decomposed(union,count):
    guard = TemplateTopology(scene(union),90,90)
    assert guard.shapes is not None and len(guard.shapes)==count
    assert not guard.cross_pairs
