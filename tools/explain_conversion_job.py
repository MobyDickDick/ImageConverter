"""Read saved job evidence without rendering or starting a conversion."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def explain(folder):
    folder = Path(folder)
    job = json.loads((folder/'job.json').read_text(encoding='utf-8'))
    files = {}
    for name in ('source.png', 'description.txt', 'sample.svg', 'result.svg',
                 'live-preview.svg', 'manual-preview.svg'):
        path = folder/name
        files[name] = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    reports = {}
    for name in ('output/refined.json', 'geometric-draft.json'):
        path = folder/name
        if path.is_file():
            reports[name] = json.loads(path.read_text(encoding='utf-8'))
    phases = []
    for name, report in reports.items():
        continuation = report.get('continuation') or report
        history = continuation.get('improvement_history') or []
        phases.append(dict(report=name, stop_reason=report.get('stop_reason'),
            continuation_stop_reason=continuation.get('stop_reason'),
            description_error=report.get('description_error'),
            evaluations=continuation.get('evaluations'),
            first_improvement=history[0] if history else None,
            last_improvement=history[-1] if history else None))
    result = files['result.svg']
    return dict(job_id=job.get('id'), seed=str(job.get('search_seed')),
        profile=job.get('profile'), status=job.get('status'), message=job.get('message'),
        files=files, phases=phases, retained_start=job.get('retained_start'),
        result_matches=[name for name, digest in files.items()
                        if name.endswith('.svg') and name!='result.svg' and result and digest==result],
        project_save=job.get('project_save'), search_stop_reason=job.get('search_stop_reason'),
        limitations=['File hashes describe the saved snapshot, not the chronology of writes.',
                      'The historical UI export choice and unsaved candidates cannot be inferred.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    print(json.dumps(explain(args.folder), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
