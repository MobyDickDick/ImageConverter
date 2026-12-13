"""Read saved raster evidence only; never import a renderer or start conversion."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

RENDERERS = ('mupdf', 'librsvg')


def summarize_comparison(comparison: dict, *, project_root: Path) -> dict:
    """Keep initial/export identity and both renderer outcomes independently."""
    records = []
    for index, case in enumerate(comparison.get('cases', [])):
        path = Path(case['path'])
        if not path.is_absolute():
            path = project_root / path
        expected = case.get('sha256')
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        identity = 'verified' if actual and actual == expected else 'missing' if actual is None else 'changed'
        renderers = case.get('renderers', {})
        complete = all(isinstance(renderers.get(name), dict)
                       and not renderers[name].get('error')
                       and isinstance(renderers[name].get('satisfactory'), bool)
                       for name in RENDERERS)
        passed = {name: renderers.get(name, {}).get('satisfactory') for name in RENDERERS}
        if identity != 'verified' or not complete:
            group = 'unverified'
        elif all(passed.values()):
            group = 'passed'
        elif passed['mupdf'] != passed['librsvg']:
            group = 'renderer_gate_disagreement'
        else:
            group = 'both_renderers_failed'
        records.append(dict(role='initial' if index == 0 else 'export',
            path=str(path), sha256=expected, actual_sha256=actual, identity=identity,
            group=group, renderers=renderers))
    return dict(candidates=records, export_count=max(0, len(records)-1),
        initial_equals_export=(records[0]['sha256'] == records[-1]['sha256']
            if len(records) > 1 and all(r['identity'] == 'verified' for r in records) else None),
        cause_proven=False, regional_evidence='not_recorded',
        limitation='Gate disagreement is not a renderer defect diagnosis or full semantic acceptance.')


def review_run(run: Path, project_root: Path) -> dict:
    records = []
    for source in sorted(run.glob('*/quality-comparison.json')):
        summary = summarize_comparison(json.loads(source.read_text(encoding='utf-8')), project_root=project_root)
        records.append(dict(case=source.parent.name,
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(), **summary))
    return dict(schema='saved_raster_review_v1', records=records,
                new_measurements=False, runtime_gain_proven=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('--project-root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    if not args.run.is_dir():
        parser.error('Saved run directory does not exist')
    print(json.dumps(review_run(args.run, args.project_root), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
