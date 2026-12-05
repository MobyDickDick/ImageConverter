# Conversion baseline v1

Frozen before Runtime development at `b5308d78e092e03c2c7a42375c20c1117cd16ec0`.
`manifest.json` binds sources, whole-family membership, intended development
inventory/relations/regions, 283 runtime files and the exact `descriptions.xml`.
The freezer only reads tracked metadata; no converter, fitter or test is invoked.

Six development sources are measured through real GUI and CLI workers. All 33
AP4 sources are separately labelled known CLI regressions. Three entire new
visual subclasses remain prospective reserves, with zero trials in this package.
Historical catalogue exposure and the absence of a human annotation audit are
explicit limitations; this is not blind independent transfer acceptance.

All test execution, conversions and certification rendering run on Actions:

```
python -m pytest -q -rA tests/test_conversion_baseline.py
python -m tools.evaluate_conversion_baseline --shard 0 --output ci-evidence/measurement
```

Repeat shards 1/2 on Ubuntu and Windows. The workflow requires all 135
measurements per platform before aggregation. Quality failures are measured;
missing evidence, changed sources/Runtime, illegal reserve trials and execution
errors fail the protocol. No quality limits are relaxed.

[Scope, accounting, independent witness limits and acceptance](../../../docs/conversion_baseline_2026-12-05.md).
