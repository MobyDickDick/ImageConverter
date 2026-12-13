"""Read persisted JSON/text only; select and freeze forty failed catalogue cases.

This preparation command never imports converter/runtime/rendering modules.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.run_catalog_conversion import reserved_inputs

CLASSES = ('panel_marks', 'disk_label', 'panel_plain', 'valve')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative(path):
    return path.resolve().relative_to(ROOT).as_posix()


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def summarize(path):
    data = read(path)
    phases = []
    for label, report in [('report', data), ('continuation', data.get('continuation'))]:
        if not isinstance(report, dict):
            continue
        scene = report.get('description_scene') or {}
        selection = report.get('model_selection') or {}
        phases.append(dict(phase=label, **{key: report.get(key) for key in (
            'stop_reason', 'evaluations', 'elapsed_seconds', 'passed', 'model_confirmed',
            'description_error', 'result', 'operators', 'native_resize_actions')},
            translation_status=scene.get('translation_status'),
            issues=scene.get('issues'), uncompiled_relations=scene.get('uncompiled_relations'),
            model_state=selection.get('state'), model_reason=selection.get('reason'),
            model_attempts=len(selection.get('attempts') or []),
            model_outcomes=dict(Counter(str(a.get('state', a.get('status', 'unknown')))
                for a in selection.get('attempts', []) if isinstance(a, dict))),
            first_improvement=(report.get('improvement_history') or [None])[0],
            last_improvement=(report.get('improvement_history') or [None])[-1]))
    return dict(path=relative(path), sha256=sha(path), phases=phases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inventory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output = args.output.resolve()
    inventory = read(args.inventory)
    names, hashes = reserved_inputs(ROOT)
    selected, pools = [], {}
    for cls in CLASSES:
        families = {}
        for row in sorted(inventory['rows'], key=lambda r: r['filename'].casefold()):
            if (row['status'] != 'pixel_fail' or row['classification']['class_id'] != cls
                    or row['filename'].casefold() in names or row['image_sha256'] in hashes):
                continue
            # Catalogue stem is only a reproducible diversity proxy, not a claim
            # that cross-references or differently named motifs are independent.
            family = re.split(r'[_\.]', row['filename'])[0].casefold()
            families.setdefault(family, row)
        values = list(families.values())
        if len(values) < 10:
            raise ValueError('Insufficient eligible families: '+cls)
        pools[cls] = len(values)
        selected.extend(values[round(i*(len(values)-1)/9)] for i in range(10))
    by_name = {r['filename'].casefold(): r for r in selected}
    jobs, errors = defaultdict(list), []
    count = 0
    # Deliberately bounded discovery: live/saved GUI jobs, not generated copies
    # in catalogue quality inventories or arbitrary third-party files.
    for folder in (ROOT/'artifacts/gui').iterdir():
        path = folder/'job.json'
        if not path.is_file():
            continue
        count += 1
        try:
            job = read(path)
            name = str(job.get('name', '')).casefold()
            if name in by_name:
                jobs[name].append((path, job))
        except (ValueError, OSError) as exc:
            errors.append(dict(path=relative(path), error=str(exc)))
    print(f'Read {count} saved GUI jobs; selected {len(selected)} cases.', flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    if (args.output/'manifest.json').exists():
        raise ValueError('Use a fresh output folder; frozen manifest already exists')
    variant_files = list((ROOT/'artifacts/converted_images/reports').iterdir())
    cases = []
    for index, row in enumerate(selected, 1):
        case_id = f'{index:02d}-{Path(row["filename"]).stem}'
        folder = args.output/case_id
        folder.mkdir(exist_ok=True)
        image, svg = ROOT/row['image'], ROOT/row['selected']['svg']
        if sha(image) != row['image_sha256'] or sha(svg) != row['selected']['svg_sha256']:
            raise ValueError('Inventory/source mismatch: '+case_id)
        (folder/'description.txt').write_text(row['description'], encoding='utf-8')
        evidence = []
        for path, job in sorted(jobs[row['filename'].casefold()],
                                key=lambda pair: pair[1].get('created', 0), reverse=True):
            reports = []
            for name in ('geometric-draft.json', 'output/refined.json'):
                report = path.parent/name
                if report.is_file():
                    try:
                        reports.append(summarize(report))
                    except (ValueError, OSError, TypeError) as exc:
                        errors.append(dict(path=relative(report), error=str(exc)))
            output_hashes = {n: sha(path.parent/n) for n in
                ('result.svg', 'geometric-draft.svg', 'live-preview.svg', 'sample.svg')
                if (path.parent/n).is_file()}
            evidence.append(dict(path=relative(path), sha256=sha(path),
                created=job.get('created'), status=job.get('status'), quality=job.get('quality'),
                description_matches=job.get('description') == row['description'],
                description_error=job.get('description_error'),
                description_resolution_error=job.get('description_resolution_error'),
                profile=job.get('profile'), seed=job.get('search_seed'),
                selected_svg_matches=[n for n, h in output_hashes.items()
                    if h == row['selected']['svg_sha256']],
                # source.png can be a decoded/re-encoded upload, so its byte hash
                # cannot certify identity with the original JPEG.
                source_sha256=sha(path.parent/'source.png') if (path.parent/'source.png').is_file() else None,
                reports=reports))
        per_variant = []
        for candidate in variant_files:
            if (candidate.name.casefold().startswith(row['variant'].casefold()+'_')
                    and candidate.suffix in {'.json', '.jsonl', '.log'} and candidate.is_file()):
                per_variant.append(dict(path=relative(candidate), sha256=sha(candidate)))
        descriptions = row['description']
        input_notes = []
        if 'Unzugeordnete Wurzelform' in descriptions or 'noch nicht fachlich' in descriptions:
            input_notes.append('Platzhalter statt vollständiger geometrischer Beschreibung vorhanden; Wirkung im Lauf nicht belegt.')
        if re.search(r'\b[Ww]ie\b|ähnlich|Hintergrund GE', descriptions):
            input_notes.append('Wiederverweis im Katalogtext; aufgelöster Workertext muss geprüft werden.')
        if '\ufffd' in descriptions:
            input_notes.append('Unicode-Ersatzzeichen im gespeicherten Text; Ursprung und Laufwirkung offen.')
        failures = {name: value.get('failures', []) for name, value in
                    row['selected']['measurement']['renderers'].items()}
        case = dict(id=case_id, filename=row['filename'], class_id=row['classification']['class_id'],
            image=row['image'], image_sha256=row['image_sha256'], selected=row['selected'],
            description_path=relative(folder/'description.txt'),
            description_sha256=sha(folder/'description.txt'),
            description=row['description'], classification=row['classification'],
            failures=failures, input_notes=input_notes, gui_jobs=evidence,
            cli_variant_files=per_variant,
            cause_status='unknown_pending_evidence_review',
            missing=['Aktuelle, revisionsgebundene Ursachenanalyse; Pixelversagen ist belegt, seine Entstehung nicht.'])
        cases.append(case)
        dump(folder/'evidence.json', case)
    manifest = dict(schema='forty-image-diagnostics-v1',
        inventory=relative(args.inventory.resolve()), inventory_sha256=sha(args.inventory),
        selection='10 je Klasse; reservierte Namen/Hashes ausgeschlossen; erster Dateiname je Stamm vor _ oder Punkt; zehn gleichmässige Indizes in sortierter Stammliste; ohne Auswahl nach Berichtverfügbarkeit.',
        family_proxy_limitation='Stämme sind keine unabhängigen visuellen Familien. Querverweise und Klassenfehler bleiben sichtbar.',
        eligible_stems=pools, scanned_gui_jobs=count, read_errors=errors,
        budgets=dict(seed=42, cli_search_seconds=120, cli_renderings=4096,
                     template_draft_seconds=120, template_draft_renderings=1000000,
                     case_wall_seconds=300), cases=cases)
    dump(args.output/'manifest.json', manifest)
    with (args.output/'selection.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        fields = ('id', 'class_id', 'filename', 'gui_jobs', 'reports', 'same_description_jobs', 'selected_svg_jobs', 'input_notes')
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for c in cases:
            writer.writerow(dict(id=c['id'], class_id=c['class_id'], filename=c['filename'],
                gui_jobs=len(c['gui_jobs']), reports=sum(len(j['reports']) for j in c['gui_jobs']),
                same_description_jobs=sum(j['description_matches'] for j in c['gui_jobs']),
                selected_svg_jobs=sum(bool(j['selected_svg_matches']) for j in c['gui_jobs']),
                input_notes='; '.join(c['input_notes'])))
    print('Prepared '+str(args.output), flush=True)


if __name__ == '__main__':
    main()
