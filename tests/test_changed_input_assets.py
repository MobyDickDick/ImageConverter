"""Structural checks of the edited inputs, without reconverting other symbols."""
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('relative,present', [
    ('artifacts/converted_images/converted_svgs/AC0050_S.svg',True),
    ('artifacts/converted_images/converted_svgs/AC0532_M.svg',True),
    ('artifacts/converted_images/converted_svgs/AC0532_S.svg',True),
    ('artifacts/samples/AC0050_S.svg',True),
    ('artifacts/samples/AC0080_S.svg',True),
    ('artifacts/samples/AC0203_M_sia.svg',True),
    ('artifacts/samples/AC0221_M_sia.svg',True),
    ('artifacts/samples/AC0221_S_sia.svg',True),
    ('artifacts/samples/AC0241_S.svg',True),
    ('artifacts/samples/AC0511_laeuft.svg',False),
    ('artifacts/samples/AC0511_offen.svg',False),
    ('artifacts/samples/AC0511_zu.svg',False),
    ('artifacts/samples/AC0531_M.svg',True),
    ('artifacts/samples/AC0532_1L_sia.svg',True),
    ('artifacts/samples/AC0532_L.svg',True),
    ('artifacts/samples/AC0532_M.svg',True),
    ('artifacts/samples/AC0532_S.svg',True),
    ('artifacts/samples/AC0532_S_sia.svg',True),
])
def test_edited_svg_inputs_are_structurally_readable(relative,present):
    path=ROOT/relative
    assert path.is_file()==present
    if present:
        root=ET.parse(path).getroot()
        assert root.tag.rsplit('}',1)[-1]=='svg'
        assert any(n.tag.rsplit('}',1)[-1] in {'path','line','rect','circle','ellipse','polygon','polyline','text'}
                   for n in root.iter())


def test_edited_description_overrides_remain_consistent_between_catalog_sources():
    paths=['artifacts/descriptions/Finale_Wurzelformen_V3.xml',
           'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml']
    tables=[{node.text:node.attrib for node in ET.parse(ROOT/path).iter('bild')} for path in paths]
    for name in ['AC0533_1L_sia.jpg','AC0533_1M_sia.jpg','AC0050_S.jpg','AC0502_2_M.jpg',
                 'AC0532_M.jpg','AC0532_S.jpg','AC0532_S_sia.jpg']:
        left,right=(table[name] for table in tables)
        assert left==right
        assert left['beschreibung_modus']=='ersetzen'
        assert left['beschreibung'].strip()
