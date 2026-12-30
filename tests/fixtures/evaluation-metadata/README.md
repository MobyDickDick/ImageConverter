# Historical evaluation metadata

The archives retain the original bytes and SHA-256 of generated reports,
tables, telemetry and duplicated description profiles. Images, vectors,
manifests and seals stay at their normal paths. No quality threshold or old
result was changed by packaging.

Pytest restores only the studies used by the selected test module (including
its tool imports), verifies their hashes and removes those temporary copies
on exit. The manual runner also releases them after terminating a blocked
worker. A locally changed file is never overwritten or removed.

For an explicit historical inspection:

    .venv\Scripts\python.exe -m tools.evaluation_metadata --restore STUDY

This only restores saved files; it does not start a conversion or benchmark.
Restored files count against the project budget. The archive/index are the
versioned source of truth for these historical reports.
