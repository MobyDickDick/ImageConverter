# Conversion baseline v1

Frozen before Runtime development at `b5308d78e092e03c2c7a42375c20c1117cd16ec0`.
`manifest.json` binds sources, whole-family membership, intended development
inventory/relations/regions, 283 runtime files and the exact `descriptions.xml`.
The freezer only reads tracked metadata; no converter, fitter or test is invoked.

Six development sources are measured through real GUI and CLI workers. All 33
AP4 sources are separately labelled known CLI regressions. Three entire new
visual subclasses were prospective candidates, with zero trials in the baseline harness.
The final source audit found existing regression use of the three-bar candidate;
it is not claimed as a new independent reserve. The active, separately sealed
families are standalone triangles, clock faces and calendar grids (21 originals):
`config/real_composition_holdout_conversion_baseline.json`. The catalogue runner
honours both this contract and prior reservations, including renamed copies,
and exposes only one selected source per conversion. The measured manifest is
retained unchanged so its hashes and all 270 measurements stay reviewable.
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

`complete_pass` is limited to the frozen external inventory/listed relations
and both existing image/description gates. It does not close complete free-text
semantic acceptance. Actual normalized descriptions and their fingerprints are
retained; the controlled neutral-name calls are not historical AP4 replay.

Accepted measurement implementation: `fdc2edad96fe26ebfe5ec46c2981203608ad50bb`.
[Actions measurement and completeness](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696259)
passed all six sets of 63 protocol tests, all 270 measurements and both
platform aggregations. [summary.json](summary.json) permanently preserves the
270 compact certificates/timings, six actual compilation witnesses, source
fingerprints, resolved environment records and raw artifact bindings.
The raw measurement Actions artifacts expire after 30 days. [checks.json](checks.json)
records all seven successful implementation workflows/84 jobs, existing
skip/xfail boundaries and all eight catalogue CSV receipts: 1744 process
completions, zero process failures/timeouts, 39 reserved sources excluded.
The broad catalogue artifacts expire after three days. Process completion
does not imply complete SVG quality acceptance. The final documentation/results
commit uses `[skip ci]`; implementation checks refer explicitly to the unchanged
code at the revision above, not to a newly tested documentation-only HEAD.

Development annotated passes per repetition: CLI 3/6, GUI 2/6 on both systems.
AP4 regressions have raster passes 15/15/15 (Ubuntu), 16/16/15 (Windows),
but no external full inventory annotation and therefore no complete semantic
certification. No conversion Runtime or gate changed. General description
translation, multi-axis geometric symmetry and positional coverage remain
subsequent work packages.

[Scope, accounting, independent witness limits and acceptance](../../../docs/conversion_baseline_2026-12-05.md).
