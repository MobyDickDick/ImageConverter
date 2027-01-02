"""Audit saved evidence only. No converter, renderer or test runner is imported."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import statistics
import subprocess

from PIL import Image, ImageOps


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def text_hash(text):
    return digest(text.encode('utf-8'))


def normalized_text(text):
    return ' '.join(text.split())  # Preserve case, punctuation and text labels.


def pixel_identity(path):
    # Match GUI upload normalization; decoding existing rasters is not rendering SVG.
    with Image.open(path) as image:
        rgba = ImageOps.exif_transpose(image).convert('RGBA')
        rgb = Image.new('RGB', rgba.size, 'white')
        rgb.paste(rgba, mask=rgba.getchannel('A'))
        return digest(f'{rgb.width}x{rgb.height}:'.encode() + rgb.tobytes())


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def saved_status(measurement):
    renderers = measurement.get('renderers', {})
    if measurement.get('error') or any(not isinstance(renderers.get(n, {}).get('satisfactory'), bool)
                                     for n in ('mupdf', 'librsvg')):
        return 'measurement_error'
    return 'pixel_pass' if all(renderers[n]['satisfactory'] for n in ('mupdf', 'librsvg')) else 'pixel_fail'


def audit(root, report_id, output):
    report = root/'artifacts/gui/catalog-quality'/report_id/'report'
    inputs = {name: (report/name).read_bytes() for name in ('manifest.json', 'summary.json', 'sources.json')}
    manifest, summary, sources = (json.loads(inputs[n]) for n in ('manifest.json', 'summary.json', 'sources.json'))
    rows = manifest['rows']
    assert manifest['summary'] == summary
    assert len(rows) == summary['catalog_bitmaps']
    assert dict(Counter(r['status'] for r in rows)) == summary['catalog_statuses']
    assert len({r['filename'] for r in rows}) == len(rows)
    output.mkdir(parents=True, exist_ok=True)

    approvals = []
    for pointer in sorted((root/'artifacts/converted_images/approved-conversions').glob('*/current.json')):
        raw = pointer.read_bytes()
        approval = json.loads(raw)
        svg = pointer.parent/(approval['svg_sha256']+'.svg')
        image = pointer.parent/'source.png'
        valid = (approval.get('verdict') == 'user_approved' and image.is_file() and svg.is_file()
                 and digest(image.read_bytes()) == approval['source_sha256'] == pointer.parent.name
                 and digest(svg.read_bytes()) == approval['svg_sha256'])
        approvals.append(dict(record=approval, valid=valid, pointer=pointer.relative_to(root).as_posix(),
                              pointer_sha256=digest(raw), pixel_id=pixel_identity(image) if valid else ''))
    by_pixels = defaultdict(list)
    for a in approvals:
        if a['valid']:
            by_pixels[a['pixel_id']].append(a)

    observations, inventory, catalog = [], [], []
    approval_matches = defaultdict(list)
    approval_failures = defaultdict(set)
    classes = defaultdict(Counter)
    distributions = defaultdict(list)
    limits_seen = Counter()
    dates = []
    metric_gate_disagreements = []
    for row in rows:
        selected = row.get('selected') or {}
        measurement = selected.get('measurement') or {}
        source_path = root/row['image']
        source_matches = source_path.is_file() and digest(source_path.read_bytes()) == row['image_sha256']
        pid = pixel_identity(source_path) if source_matches else ''
        bound_paths = [p for p in selected.get('all_paths', [])
                       if (root/p).is_file() and digest((root/p).read_bytes()) == selected['svg_sha256']]
        svg_binding = ('selected_path_matches' if selected.get('svg') in bound_paths else
                       'alternate_path_matches' if bound_paths else 'no_current_matching_copy')
        matching = [a for a in by_pixels.get(pid, []) if a['record']['svg_sha256'] == selected.get('svg_sha256')]
        if not bound_paths and matching:
            a = matching[0]
            bound_paths = [(Path(a['pointer']).parent/(a['record']['svg_sha256']+'.svg')).as_posix()]
            svg_binding = 'manual_approval_copy_matches'
        exact = [a for a in matching if normalized_text(a['record'].get('description', '')) == normalized_text(row['description'])]
        manual_status = ('approved_exact_pair_and_description' if exact else
                         'approved_pair_description_differs' if matching else
                         'other_svg_approved_for_same_pixels' if by_pixels.get(pid) else
                         'no_verified_approval_found' if source_matches else 'source_identity_unverified')
        for a in by_pixels.get(pid, []):
            candidate = next((c for c in row.get('candidates', []) if c['svg_sha256'] == a['record']['svg_sha256']), None)
            if candidate:
                for measured in candidate['measurement'].get('renderers', {}).values():
                    approval_failures[a['pointer']].update(measured.get('failures', []))
            approval_matches[a['pointer']].append(dict(filename=row['filename'],
                description_matches=normalized_text(a['record'].get('description', '')) == normalized_text(row['description']),
                saved_pixel_status=saved_status(candidate['measurement']) if candidate else 'no_saved_measurement'))
        archive = row.get('archive', {})
        archive_pair_matches = bool(archive.get('source_matches') and archive.get('svg_hash_matches')
                                   and archive.get('image_hash_matches') and archive.get('svg') in selected.get('all_paths', []))
        classification = row.get('classification', {})
        classes[classification.get('class_id', 'unknown')][row['status']] += 1
        catalog.append(dict(filename=row['filename'], status=row['status'],
                            image_sha256=row['image_sha256'], svg_sha256=selected.get('svg_sha256', ''),
                            source_bytes_match=source_matches, svg_binding=svg_binding if selected else 'no_svg',
                            manual_review_status=manual_status))
        if row['status'] != 'pixel_pass':
            continue
        assert saved_status(measurement) == 'pixel_pass'
        renderers = measurement['renderers']
        for name, measured in renderers.items():
            limits_seen[json.dumps(measured['limits'], sort_keys=True)] += 1
            for metric, value in measured['metrics'].items():
                distributions[name+'/'+metric].append(value)
            m, lim = measured['metrics'], measured['limits']
            metric_pass = (m['normalized_mse'] <= lim['max_normalized_mse'] and
                           m['foreground_mse'] <= lim['max_foreground_mse'] and
                           m['edge_alignment'] >= lim['min_edge_alignment'] and
                           m['foreground_iou'] >= lim['min_foreground_iou'])
            if not metric_pass or measured.get('failures'):
                metric_gate_disagreements.append([row['filename'], name])
        dates.append(measurement.get('measured_at', ''))
        preferred = all(r['metrics']['normalized_mse'] <= .0005 and r['metrics']['foreground_mse'] <= .005
                        and r['metrics']['foreground_iou'] >= .97 and r['metrics']['edge_alignment'] >= .90
                        for r in renderers.values())
        record = dict(filename=row['filename'], class_id=classification.get('class_id', 'unknown'),
            description_issue=classification.get('description_issue') or '',
            image=row['image'], image_sha256=row['image_sha256'], image_bytes_match=source_matches,
            description_sha256=text_hash(row['description']), description_source=row['description_source'],
            svg=selected['svg'], svg_sha256=selected['svg_sha256'], svg_binding=svg_binding,
            matching_svg_copy=bound_paths[0] if bound_paths else '',
            measured_at=measurement.get('measured_at', ''), pixel_status='pixel_pass',
            independent_semantic_status='unverified',
            manual_review_status=manual_status,
            manual_approval_records='|'.join(a['pointer'] for a in matching),
            manual_approval_kinds='|'.join(sorted({a['record']['kind'] for a in matching})),
            saved_template_copy_matches=any(p.startswith('artifacts/samples/') for p in selected.get('all_paths', [])),
            archived=row['archived'], archive_pair_matches=archive_pair_matches,
            archive_description_matches=archive.get('description_matches_catalog', False),
            archive_evidence_exists=archive.get('evidence_exists', False),
            archive_evidence=archive.get('evidence') or '', archive_execution_mode=archive.get('execution_mode') or '',
            conversion_strategy='unknown', strategy_evidence='not recorded in catalog measurement',
            preferred_search_target_both_renderers=preferred)
        for name in ('mupdf', 'librsvg'):
            for metric, value in renderers[name]['metrics'].items():
                record[name+'_'+metric] = value
        inventory.append(record)
        observations.append(dict(filename=row['filename'], image_sha256=row['image_sha256'],
            description=row['description'], description_sha256=record['description_sha256'],
            selected=dict(svg=selected['svg'], svg_sha256=selected['svg_sha256'],
                          all_paths=selected['all_paths'], measurement=measurement),
            independent_semantic_status='unverified', manual_approval_records=[dict(
                pointer=a['pointer'], pointer_sha256=a['pointer_sha256'], approval=a['record']) for a in matching]))

    manual_rows = []
    for a in approvals:
        matches = approval_matches[a['pointer']]
        statuses = sorted({m['saved_pixel_status'] for m in matches})
        manual_rows.append(dict(pointer=a['pointer'], pointer_sha256=a['pointer_sha256'],
            valid_source_and_svg=a['valid'], filename=a['record']['filename'],
            svg_sha256=a['record']['svg_sha256'], source_png_sha256=a['record']['source_sha256'],
            description_sha256=text_hash(a['record'].get('description', '')), kind=a['record']['kind'],
            catalog_matches='|'.join(m['filename'] for m in matches),
            description_matches_catalog=any(m['description_matches'] for m in matches),
            saved_pixel_statuses='|'.join(statuses) or 'not_matched_to_catalog_source',
            saved_failure_reasons='|'.join(sorted(approval_failures[a['pointer']]))))
    manual_status_counts = Counter(r['manual_review_status'] for r in inventory)
    failed_positive = [r for r in manual_rows if r['saved_pixel_statuses'] == 'pixel_fail']
    reason_counts = Counter(reason for r in failed_positive for reason in r['saved_failure_reasons'].split('|') if reason)
    source_differences = []
    for name, expected in sources.get('source_sha256', {}).items():
        path = root/name
        actual = digest(path.read_bytes()) if path.is_file() else None
        if actual != expected:
            source_differences.append(dict(path=name, recorded_sha256=expected, current_sha256=actual))
    result = dict(schema='conversion_success_inventory_v1',
        audit_created_at=datetime.now(timezone.utc).isoformat(),
        source_report_id=report_id, source_generated_at=summary['generated_at'],
        source_commit_at_audit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
        source_report_sha256={name:digest(raw) for name,raw in inputs.items()},
        source_report_metadata=sources,
        operations=dict(new_conversions=0, new_svg_renders=0, new_test_runs=0, raster_decoding_for_identity_only=True),
        catalog_counts=summary['catalog_statuses'], success_rows=len(inventory),
        semantic_evidence=dict(independent_confirmed=0, unverified=len(inventory),
                               note='Catalog worker does not pass descriptions to measure_quality.'),
        manual_approval_pointers=len(approvals), valid_manual_pointers=sum(a['valid'] for a in approvals),
        pixel_pass_manual_status_counts=dict(manual_status_counts),
        manual_pointer_saved_statuses=dict(Counter(r['saved_pixel_statuses'] for r in manual_rows)),
        manual_positive_pixel_failures=dict(total=len(failed_positive),
            same_description=sum(r['description_matches_catalog'] for r in failed_positive),
            failure_reasons=dict(reason_counts),
            interpretation='Disagreement with positive human labels, not a calibrated false-negative rate.'),
        archive_pair_matches=sum(r['archive_pair_matches'] for r in inventory),
        archived_pixel_passes=sum(r['archived'] for r in inventory),
        source_bytes_match_counts=dict(Counter(str(r['image_bytes_match']) for r in inventory)),
        svg_binding_counts=dict(Counter(r['svg_binding'] for r in inventory)),
        description_issue_counts=dict(Counter(r['description_issue'] or 'none_recorded' for r in inventory)),
        preferred_target_count=sum(r['preferred_search_target_both_renderers'] for r in inventory),
        graded_overlap_needed_count=sum(any(r[name+'_foreground_iou_binary'] < .85
                                           for name in ('mupdf', 'librsvg')) for r in inventory),
        measurement_date_range=[min(dates), max(dates)],
        observed_limits=[dict(limits=json.loads(k), renderer_observations=n) for k,n in limits_seen.items()],
        class_counts={k:dict(v) for k,v in sorted(classes.items())},
        metric_distributions={k:dict(min=min(v), median=statistics.median(v), max=max(v)) for k,v in sorted(distributions.items())},
        metric_gate_inconsistencies=metric_gate_disagreements,
        report_source_signature_differences=source_differences,
        calibration=dict(status='incomplete', negative_human_labels=0,
            false_positive_rate=None, false_negative_rate=None,
            reason='Positive approvals are available, but no systematic rejected pairs; no representative held-out human labels.'))
    assert len(inventory) == summary['catalog_statuses']['pixel_pass']
    assert not metric_gate_disagreements
    # Abort rather than mixing report revisions if another process replaced a pinned file.
    assert all((report/name).read_bytes() == raw for name,raw in inputs.items())
    write_csv(output/'conversion_success_inventory_v1.csv', inventory)
    write_csv(output/'catalog_status_inventory_v1.csv', catalog)
    write_csv(output/'manual_approval_inventory_v1.csv', manual_rows)
    (output/'saved_success_observations_v1.json').write_text('[\n'+',\n'.join(
        json.dumps(row, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
        for row in observations)+'\n]\n', encoding='utf-8')
    write_json(output/'audit_summary.json', result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['source_report_metadata', 'metric_distributions', 'class_counts']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument('--report-id', required=True)
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    audit(args.root.resolve(), args.report_id, args.output.resolve())
