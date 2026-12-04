"""Compare repeated AP2 Actions measurements without hiding failed attempts."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics


def compare(directory, repeats):
    pairs = []
    regressions = []
    for index in range(repeats):
        before = json.loads((directory/f'baseline-{index}.json').read_text(encoding='utf-8'))
        after = json.loads((directory/f'proposed-{index}.json').read_text(encoding='utf-8'))
        if before['manifest_sha256'] != after['manifest_sha256']:
            raise ValueError('Compared input manifests differ')
        if [c['name'] for c in before['cases']] != [c['name'] for c in after['cases']]:
            raise ValueError('Compared case inventories differ')
        rows = []
        for old, new in zip(before['cases'], after['cases']):
            if old['passed'] and not new['passed']:
                regressions.append(dict(repeat=index, name=new['name'], reason=new['reason']))
            if new['renderings'] > 448:
                raise ValueError('Shared rendering budget exceeded: '+new['name'])
            rows.append(dict(name=new['name'], family=new['family'],
                before={k: old[k] for k in ('passed', 'reason', 'seconds', 'renderings', 'error')},
                after={k: new[k] for k in ('passed', 'reason', 'seconds', 'renderings', 'error')}))
        def totals(report):
            rows = [c for c in report['cases'] if c['family'] == 'disk_arrow']
            return dict(passed=sum(c['passed'] for c in rows), count=len(rows),
                        seconds=sum(c['seconds'] for c in rows),
                        renderings=sum(c['renderings'] for c in rows))
        pairs.append(dict(repeat=index, before=totals(before), after=totals(after), cases=rows,
                          before_sources=before['sources'], after_sources=after['sources']))
    median = {side: {key: statistics.median(p[side][key] for p in pairs)
                     for key in ('passed', 'seconds', 'renderings')} for side in ('before', 'after')}
    return dict(scope='known development cohort; no unseen or catalogue-wide claim',
                pairs=pairs, median=median, regressions=regressions,
                faster_with_equal_success=(median['after']['passed'] >= median['before']['passed']
                                          and median['after']['seconds'] <= median['before']['seconds']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--repeats', type=int, default=3)
    args = parser.parse_args()
    report = compare(args.directory, args.repeats)
    (args.directory/'comparison.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    if report['regressions']:
        raise SystemExit('A previously passing case failed; see the unfiltered evidence')


if __name__ == '__main__':
    main()
