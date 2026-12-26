"""Uploaded SVGs are real optimization inputs, with a measured no-regression contract."""
from __future__ import annotations

import io

from PIL import Image
import pytest

from src.imageConverterSample import prepare_sample, refine, render_svg

SAMPLE = b'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><circle cx="28" cy="33" r="17" fill="#884466" stroke="black" stroke-width="2"/></svg>'


def test_sample_renderer_preserves_native_gradient_and_rgb_channels():
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20">'
           '<defs><linearGradient id="paint"><stop stop-color="#ff0000"/>'
           '<stop offset="1" stop-color="#ffffff"/></linearGradient></defs>'
           '<rect width="40" height="20" fill="url(#paint)"/></svg>')
    image = render_svg(prepare_sample(svg.encode(), 40, 20), 40, 20)
    assert image[10, 2, 0] > 240 and image[10, 2, 2] < 60
    assert image[10, 37].min() > 210


@pytest.mark.parametrize("content", [
    b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><image href="file:///C:/secret.png"/></svg>',
    b'<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(https://example.org/x)"/></svg>',
    b'<!DOCTYPE svg [<!ENTITY x "hello">]><svg/>',
    b'<html/>',
    b'not an svg',
])
def test_samples_reject_active_external_or_invalid_content(content):
    with pytest.raises((ValueError, SyntaxError)):
        prepare_sample(content, 64, 64)


@pytest.mark.parametrize('attribute', ['href', 'xlink:href'])
def test_local_gradient_inheritance_preserves_paint(attribute):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="40" height="20">'
           '<defs><linearGradient id="base"><stop stop-color="#ff0000"/>'
           '<stop offset="1" stop-color="#ffffff"/></linearGradient>'
           f'<linearGradient id="paint" {attribute}="#base"/></defs>'
           '<rect width="40" height="20" fill="url(#paint)"/></svg>')
    image = render_svg(prepare_sample(svg.encode(), 40, 20), 40, 20)
    assert image[10, 2, 0] > 240 and image[10, 2, 2] < 60
    assert image[10, 37].min() > 210


@pytest.mark.parametrize('definitions', [
    '<linearGradient id="paint" href="https://example.org/a.svg#base"/>',
    '<linearGradient id="paint" href="file:///C:/secret.svg#base"/>',
    '<linearGradient id="paint" href="data:image/svg+xml,anything"/>',
    '<linearGradient id="paint" href="#missing"/>',
    '<linearGradient id="paint" href="#paint"/>',
    '<linearGradient id="paint" href="#other"/><linearGradient id="other" href="#paint"/>',
    '<rect id="base"/><linearGradient id="paint" href="#base"/>',
    '<linearGradient id="base"/><linearGradient id="base"/><linearGradient href="#base"/>',
    '<linearGradient id="base"/><rect href="#base"/>',
    '<linearGradient id="base"/><linearGradient xmlns:fake="urn:unknown" fake:href="#base"/>',
    '<linearGradient id="base"/><linearGradient id="other"/><linearGradient href="#base" xlink:href="#other"/>',
])
def test_local_gradient_exceptions_reject_external_invalid_and_cyclic_links(definitions):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
           f'<defs>{definitions}</defs></svg>')
    with pytest.raises(ValueError):
        prepare_sample(svg.encode(), 40, 20)


def test_local_gradient_chain_depth_is_bounded_independently_of_xml_nesting():
    definitions = ''.join(f'<linearGradient id="g{i}" href="#g{i+1}"/>' for i in range(65))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg"><defs>{definitions}<linearGradient id="g65"/></defs></svg>'
    with pytest.raises(ValueError, match='maximal 64'):
        prepare_sample(svg.encode(), 40, 20)


def test_sample_uses_original_canvas_and_keeps_shapes():
    import xml.etree.ElementTree as ET
    root = ET.fromstring(prepare_sample(SAMPLE, 128, 96))
    assert root.get("width") == "128"
    assert root.get("height") == "96"
    assert root.get("viewBox") == "0 0 64 64"
    assert len(list(root)) == 1


def test_inkscape_editor_metadata_is_removed_without_losing_geometry_or_styles():
    from xml.etree import ElementTree as ET
    content = b'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"
      xmlns:sodipodi="http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd" width="30" height="40" inkscape:version="1.4">
      <sodipodi:namedview><inkscape:grid/></sodipodi:namedview>
      <metadata><foreign xmlns="urn:editor">inert editor metadata</foreign></metadata>
      <rect x="3" y="4" width="8" height="8" transform="translate(1 2)" style="fill:#123456;stroke:#778899;stroke-width:0.3"/>
      </svg>'''
    prepared = prepare_sample(content, 30, 40)
    root = ET.fromstring(prepared)
    assert len(root) == 1
    assert 'inkscape' not in prepared and 'namedview' not in prepared and 'metadata' not in prepared
    rect = root[0]
    assert rect.get('transform') == 'translate(1 2)'
    assert rect.get('fill') == '#123456' and rect.get('stroke-width') == '0.3'


def test_foreign_visual_nodes_are_still_rejected():
    with pytest.raises(ValueError, match='nicht unterstütztes Element'):
        prepare_sample(b'<svg xmlns="http://www.w3.org/2000/svg"><rect xmlns="urn:unknown"/></svg>', 20, 40)


def test_sample_refinement_measurably_improves_pixels_and_preserves_input(tmp_path):
    source, sample, output = (tmp_path / name for name in ("source.png", "sample.svg", "result.svg"))
    target_svg = '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><circle cx="32" cy="32" r="20" fill="#287ec4" stroke="black" stroke-width="2"/></svg>'
    Image.fromarray(render_svg(target_svg, 64, 64)).save(source)
    sample.write_bytes(SAMPLE)
    report = refine(source, sample, output, "Ein blauer Kreis mit schwarzem Rand.", 2)
    assert report["improved"]
    assert report["final_mse"] < report["initial_mse"] * 0.5
    assert report["accepted"] > 0
    assert output.is_file() and output.with_suffix(".json").is_file()
    assert sample.read_bytes() == SAMPLE
    assert "circle" in output.read_text()


def test_pixel_passing_deformed_sample_is_rejected_by_its_head_contract(tmp_path):
    from pathlib import Path
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    root = Path(__file__).resolve().parents[1]
    sample = root/'tests/fixtures/arrow_pair_deformed_sample.svg'
    description = (root/'tests/fixtures/descriptions/arrow_pair_bottom_user.txt').read_text(encoding='utf-8-sig')
    source = root/'artifacts/images_to_convert/AC0030_L.jpg'
    report = refine(source, sample, tmp_path/'result.svg', description, .01)
    assert report['restarted_from_description']
    assert report['template_rejection'] == 'invalid_described_arrow_head'
    assert not report['result']
    assert not (tmp_path/'result.svg').exists()
    with pytest.raises(ValueError, match='invalid_described_arrow_head'):
        validate_svg_assertions(sample.read_text(encoding='utf-8'), description_assertions(description))


def test_matching_sample_never_gets_worse_and_reports_description_conflict(tmp_path):
    source, sample, output = (tmp_path / name for name in ("source.png", "sample.svg", "result.svg"))
    sample.write_bytes(SAMPLE)
    Image.fromarray(render_svg(SAMPLE.decode(), 64, 64)).save(source)
    report = refine(source, sample, output, "Das Motiv enthält genau zwei Kreise, ohne Text.", .01)
    assert report['template_rejection'] == 'logical_object_count:circle:2:1'
    assert not report['result'] and not output.exists()


def test_accepted_redraw_keeps_its_square_and_connected_geometry(tmp_path):
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    # A new catalogue run may overwrite the production draft. Preserve the
    # hash-pinned accepted redraw rather than testing whichever draft is latest.
    import hashlib
    sample = root/'tests/fixtures/accepted_square_damper.svg'
    assert hashlib.sha256(sample.read_bytes()).hexdigest() == '29f5662c7bfa6e1aa5bc8a1d2b44acc2fdbf9afbb94790847a4e954069252eab'
    source = root/'artifacts/images_to_convert/AC0501_S_sia.jpg'
    output = tmp_path/'result.svg'
    report = refine(source, sample, output, 'Ein Quadrat, vier Linien und ein Kreis.', 2)
    assert report['passed']
    from xml.etree import ElementTree as ET
    nodes = list(ET.parse(output).getroot().iter())
    for identity in ('square', 'square_diagonals', 'stem', 'damper', 'joint'):
        assert len([n for n in nodes if n.get('id') == identity]) == 1
    # The shared search can replace a straight path by an analytic line,
    # while retaining the actual square, crossed diagonals and connected joint.
    assert next(n for n in nodes if n.get('id') == 'square').tag.endswith('rect')
    assert next(n for n in nodes if n.get('id') == 'joint').tag.endswith('circle')


def test_gui_attaches_sample_and_carries_it_into_retry(tmp_path, monkeypatch):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, "catalog_descriptions", lambda: {})
    manager = gui.Jobs(tmp_path / "jobs")
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "white").save(buffer, "PNG")
    original = manager.upload("original.png", buffer.getvalue())
    attached = manager.attach_sample(original["id"], "vorher.svg", SAMPLE)
    assert attached["sample"] and attached["sample_name"] == "vorher.svg"
    manager.jobs[attached["id"]]["status"] = "done"
    monkeypatch.setattr(manager, "run", lambda job_id: None)
    retry = manager.start(attached["id"], "Ein Kreis", "quick")
    assert retry["id"] != attached["id"]
    assert retry["sample"]
    assert (manager.folder(retry["id"]) / "sample.svg").is_file()
    manager.cancel(retry["id"])
    removed = manager.attach_sample(retry["id"], "", None)
    assert not removed["sample"]
    assert (manager.folder(original["id"]) / "sample.svg").exists()
    manager.close()


def test_inkscape_vendor_css_properties_remain_well_formed_on_upload():
    from pathlib import Path
    from xml.etree import ElementTree as ET
    sample = Path(__file__).parent/'fixtures/sample_import/inkscape_vendor_properties.svg'
    original = sample.read_bytes()
    prepared = prepare_sample(original,40,80)
    root = ET.fromstring(prepared)
    assert root.get('width')=='40' and root.get('height')=='80'
    assert root.get('viewBox')=='0 0 59.684605 106.04499'
    ring = root.find('.//{*}path[@id="path2-7-1"]')
    label = root.find('.//{*}path[@id="text7"]')
    assert '-inkscape-stroke:none' in ring.get('style','')
    assert '-inkscape-font-specification' in label.get('style','')
    assert ring.get('fill')=='#d5ddd2' and label.get('fill')=='#808080'
    assert not any(key.startswith('-') for element in root.iter() for key in element.attrib)
    assert len(list(root.iter()))==len(list(ET.fromstring(original).iter()))
    assert sample.read_bytes()==original


def test_css_only_properties_survive_stylesheet_inlining_without_becoming_xml_attributes():
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    svg = ('<svg><style>.drawing {-inkscape-stroke:none;--local-paint:red !important;fill:blue}</style>'
           '<path class="drawing" style="--local-paint:green;stroke:gray" d="M0 0 L1 1"/></svg>')
    root = ET.fromstring(inline_simple_svg_styles(svg))
    path = root.find('path')
    assert path.get('fill')=='blue' and path.get('stroke')=='gray'
    assert '--local-paint:red !important' in path.get('style','')
    assert '-inkscape-stroke:none' in path.get('style','')
    assert path.get('--local-paint') is None


def test_css_names_do_not_create_event_or_resource_xml_attributes():
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    root = ET.fromstring(inline_simple_svg_styles('<svg><path style="onload:unused;href:local;fill:red"/></svg>'))
    path=root.find('path')
    assert path.get('fill')=='red'
    assert path.get('onload') is None and path.get('href') is None
