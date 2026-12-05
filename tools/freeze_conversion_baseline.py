"""Write a prospective baseline manifest from tracked metadata, never run fits."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT/'artifacts/evaluation/conversion_baseline_v1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git_bytes(revision, path):
    return subprocess.check_output(['git', 'show', f'{revision}:{path}'], cwd=ROOT)


def runtime_hashes(revision):
    paths = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision, 'src'],
                                    cwd=ROOT, text=True).splitlines()
    return {p: digest(git_bytes(revision, p)) for p in paths if p.endswith('.py')}


def freeze():
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    rows = list(csv.DictReader(io.StringIO(git_bytes(revision,
        'artifacts/catalog_classes/classes.csv').decode('utf-8-sig')), delimiter=';'))
    xml = git_bytes(revision, 'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml')
    mapping = {e.text.strip(): e.get('beschreibung', '') for e in ET.fromstring(xml).iter('bild') if e.text}
    ap4 = json.loads(git_bytes(revision, 'artifacts/evaluation/adaptive_catalogue_v1/manifest.json'))
    # Reserve entire visual subclasses, not just different filenames or sizes.
    # Old broad class labels contain unrelated motifs (e.g. valves labelled chords).
    # Preserve prior reservations; these prospective families have no trials in
    # this package, but historical catalogue/batch exposure is NOT excluded.
    specifications = [
        ('development', 'two_way_actuator', ['AC0204_M_sia.jpg', 'AC0204_L_sia.jpg'],
         dict(square=1, triangle=2, line=3),
         ['two_triangles_share_vertex', 'head_stem_to_shared_vertex', 'square_diagonals'],
         [dict(name='head', box=[0, .15, .55, .9]), dict(name='wings', box=[.52, 0, 1, 1]),
          dict(name='junction', box=[.43, .3, .87, .7])]),
        ('development', 'square_single_stem', ['AC0701_M.jpg', 'AC0701_L.jpg'],
         dict(square=1, line=1), ['stem_at_square_bottom_midpoint'],
         [dict(name='head', box=[0, 0, 1, .67]), dict(name='stem', box=[.3, .5, .7, 1])]),
        ('development', 'circle_two_chords_and_t', ['AC0411_M.jpg', 'AC0411_L.jpg'],
         dict(circle=1, line=4), ['two_chords_on_circle', 'inner_tee'],
         [dict(name='left_chord', box=[0, 0, .45, 1]),
          dict(name='right_chord', box=[.55, 0, 1, 1]), dict(name='tee', box=[.3, .2, .7, .92])]),
        ('reserved', 'standalone_triangles', ['GE0034.jpg'], dict(triangle=1), [], []),
        ('reserved', 'clock_dial', ['GE0044_M.jpg'], None,
         ['hands_share_pivot', 'dial_marks_and_labels'], []),
        ('reserved', 'three_bars', ['AC0511_M.jpg'], dict(line=3), ['parallel_equal_spaced_bars'], []),
    ]
    tracked = subprocess.check_output(['git', 'ls-tree', '-r', '--name-only', revision,
        'artifacts/images_to_convert'], cwd=ROOT, text=True).splitlines()
    by_name = {Path(p).name: p for p in tracked}
    families, cases = [], []
    for split, family, selected, counts, relations, regions in specifications:
        members = sorted(r['filename'] for r in rows if r['subclass_id'] == family)
        families.append(dict(id=family, split=split, members=[dict(path=by_name[n],
            sha256=digest(git_bytes(revision, by_name[n]))) for n in members],
            descendants='All sizes, crops, recolourings, rotations, renames and derived samples stay in this split.',
            selected=selected, converter_trials=0 if split == 'reserved' else None,
            annotation_gaps=(['Exact native inventory, text and full relations require independent annotation.']
                             if counts is None else [])))
        for name in selected:
            cases.append(dict(name=Path(name).stem, path=by_name[name], family=family, split=split,
                sha256=digest(git_bytes(revision, by_name[name])),
                raw_description=mapping.get(name, ''),
                expected=dict(inventory=counts, relations=relations, regions=regions),
                annotation_method='Agent inspected original JPEG only; no converter, detector or SVG; no human audit.',
                paths=['cli', 'gui'] if split == 'development' else [],
                shard=next(i for i, s in enumerate(specifications[:3]) if s[1] == family)
                      if split == 'development' else None))
    for index, item in enumerate(ap4['cases']):
        if item['name'] in {c['name'] for c in cases}:
            raise ValueError('Duplicate AP4 case')
        cases.append(dict(name=item['name'], path=item['image'], family='ap4:'+item['family'],
            split='regression', sha256=item['image_sha256'],
            raw_description=mapping.get(Path(item['image']).name, ''),
            expected=None, paths=['cli'], shard=index % 3,
            annotation_gaps=['AP4 external inventory/relations not annotated; runtime/raster pass is not full semantic certification.']))
    # Literal source/history exposure audit is metadata only, not a claim of
    # blind provenance. Save hits rather than selecting again after seeing them.
    audit = []
    for family in families:
        if family['split'] != 'reserved':
            continue
        stems = [Path(n).stem for n in family['selected']]
        result = subprocess.run(['git', 'grep', '-n', '-I', '-F', '-e', stems[0], revision,
            '--', 'src', 'tests', 'tools', 'docs'], cwd=ROOT, capture_output=True)
        if result.returncode not in (0, 1):
            raise RuntimeError(result.stderr.decode())
        audit.append(dict(family=family['id'], representative=stems[0],
                          hits=result.stdout.decode('utf-8', errors='replace')))
    data = dict(schema='conversion-baseline-v1', revision=revision,
        runtime_sha256=runtime_hashes(revision),
        descriptions='artifacts/evaluation/conversion_baseline_v1/descriptions.xml',
        descriptions_sha256=digest(xml), families=families, cases=cases,
        repeats=3, seed=42, shards=3,
        budgets=dict(cli_seconds=35., cli_max_seconds=45., cli_renderings=1000000,
                     gui_profile='quick', gui_seconds=35., gui_max_seconds=45.,
                     gui_model_renderings=4096, gui_draft_renderings=1000000,
                     process_timeout_seconds=100.),
        budget_scope='Equal 45s search caps; native GUI model/draft slices retained. Paths are separate strata, not equal-render-budget competing algorithms.',
        reserve_policy='No conversion, fitting, description compilation or result-based selection for reserved families in this package. Historically exposed catalogue; prospective reserve, not blind holdout.',
        prior_reserves='Existing sealed families including HC0010 and Rail remain untouched.',
        annotation_limitations='Development counts, listed relations and regional boxes are independently fixed before trials. Generic curves, text, hidden topology and unlisted relations are unverified. No human audit.',
        source_audit=audit)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    for name, content in [('descriptions.xml', xml), ('manifest.json',
            (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))]:
        with (EVIDENCE/name).open('xb') as stream:
            stream.write(content)
    print(json.dumps(dict(revision=revision, cases=len(cases), reserved_families=3,
                         runtime_files=len(data['runtime_sha256']))))


if __name__ == '__main__':
    freeze()
