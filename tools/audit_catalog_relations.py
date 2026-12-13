"""Read saved KATALOG-04 evidence; never run validators, renderers or converters."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
CASES = ('31-AC0202_M_sia', '34-AC0224_M_sia', '05-AC0722_1_L',
         '06-AC0901_L', '10-WT_L', '16-AC0934_L', '35-AC0242_L')
DRAW = {'rect', 'circle', 'ellipse', 'line', 'polygon', 'polyline', 'path', 'text'}
EXCLUDED = {'defs', 'clipPath', 'mask', 'marker', 'pattern', 'symbol', 'metadata'}


def saved_nodes(root):
    """Raw elements and inherited transforms, without geometric certification."""
    nodes = []

    def visit(node, location=(), transforms=()):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag in EXCLUDED:
            return
        if node.get('transform'):
            transforms = (*transforms, node.get('transform'))
        if tag in DRAW:
            nodes.append(dict(location=list(location), tag=tag, attributes=dict(node.attrib),
                              transform_chain=list(transforms),
                              text=''.join(node.itertext()) if tag == 'text' else ''))
        for index, child in enumerate(node):
            visit(child, (*location, index), transforms)

    visit(root)
    return nodes


def audit(root=ROOT):
    base = root / 'docs/diagnostics_40_2026-12-13'
    review = json.loads((root / 'docs/diagnostics_40_run_review_2026-12-13.json').read_text(encoding='utf-8'))
    text_audit = json.loads((root / 'docs/katalog_02_source_findings_2026-12-13.json').read_text(encoding='utf-8'))
    records = []
    for case in CASES:
        folder = base / case
        files = {name: (folder / name).read_bytes() for name in ('original.jpg', 'description.txt', 'selected.svg')}
        source = next(row for row in text_audit['records'] if row['case'] == case)
        historical = next(row for row in review['records'] if row['case'] == case)
        records.append(dict(case=case,
            evidence_files={name: dict(path=str((folder / name).relative_to(root)).replace('\\', '/'),
                                      sha256=hashlib.sha256(data).hexdigest()) for name, data in files.items()},
            historical_worker_text=files['description.txt'].decode('utf-8'),
            source=source['source'], references=source['references'],
            historical_description_errors=historical['description_errors'],
            svg_nodes=saved_nodes(ET.fromstring(files['selected.svg'])),
            annotation='See katalog_04_relations_2026-12-13.md; raw SVG nodes are not logical objects.'))
    return dict(scope='Saved evidence and raw XML only; no new runtime or quality evaluation', records=records)


if __name__ == '__main__':
    output = ROOT / 'docs/katalog_04_relation_findings_2026-12-13.json'
    output.write_text(json.dumps(audit(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
