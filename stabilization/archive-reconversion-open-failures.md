# Open archive reconversion failures at 0e8e22d08

PR #2160 current complete CI: 106 checks, 98 successful, 7 skipped, one failed
job. The only failed test is
`tests/test_satisfactory_archive.py::test_every_archived_satisfactory_image_is_reconverted_and_checked`.
GitHub run 52332087070, job 161853490121. The test contains 379 archived cases;
its enclosing shard took 36m32s. Existing CI evidence was inspected without
starting the complete archive locally. Nine cases have no exported SVG:

| Case | Mode | Evidence from conversion log |
| --- | --- | --- |
| AC0724_1_L | semantic-only | description_geometry_ir_no_valid_candidate |
| AC0724_1_M | semantic-only | description_geometry_ir_no_valid_candidate |
| AC0724_1_S | semantic-only | description_geometry_ir_no_valid_candidate |
| GE1003_L | semantic-only | primitive_relation:description_scene:missing_related_objects |
| AC0813_L | standard | primitive_relation:description_scene:broken_vertical_symmetry |
| AC0813_M | standard | primitive_relation:description_scene:broken_vertical_symmetry |
| AC0836_L | standard | logical_object_count:line:1:2 |
| AC0836_S | standard | logical_object_count:line:1:2 |
| AC0838_M | standard | primitive_relation:description_scene:broken_relations |

## First family requires a consistent specification

AC0724_1 describes a square and handle, but no interior mark. The existing
`tests/test_diagonal_square_kelle_runtime.py` explicitly requires that the
undescribed interior mark never receives full certification. The current
archive aggregate instead requires successful regeneration from that same
incomplete description. The historical SVGs contain the extra mark path.
All three historical SVGs also fail current description validation with
`primitive_relation:description_scene:uncompiled_relations:symmetry`:
the text replaces the circle with a square, then still refers to a symmetry
axis of the circle.

Do not remove these cases, weaken semantic gates, claim missing output is a
pass, or silently amend immutable historical evidence. Clarification needed:
retain them as explicit negative cases with verified rejection evidence, or
provide a corrected description that explicitly declares the interior mark
and the intended square/handle symmetry. The original image/SVG/history must
remain preserved in either approach.

No product/test behavior changed. No new test was added; manual `new` remains
empty. No commit or push was made, and main remains unchanged. Other six cases
remain separate root causes; the whole archive is not green.


## User-authorized correction of AC0724_1_L/M/S

The user explicitly requested adding the interior mark and correct symmetry.
The image shows an upright light T. All three exact variant descriptions now
name horizontal text "T" as the interior mark and bind the right-facing,
horizontal handle to an axis of the square (not a circle and not the entire
scene containing text). Both catalogs, archive index/XML, and the acceptance
source manifest agree. The prior manifest description is retained as revision
provenance; historical acceptance reports, image and SVG bytes are unchanged.

The existing scene compiler now binds a uniquely named square to its unique
handle via the same strict axial predicate used for circles. Existing circle
bindings stay supported, including mixed-circle/square scenes. The native IR
carries the explicit body-center requirement into the existing labelled-square
fitter, which keeps the handle exactly centered during registration.

New real CLI regression cases were run sequentially under Windows:
L 17.16 s, M 13.10 s, S 12.17 s. Each rechecks exactly one archive input with
reference-SVG access blocked, validates current object/text/symmetry claims,
checks the established archive acceptance plus both renderers' quality gates,
and verifies original image/SVG hashes. The strict offset-handle negative
passes (2.12 s); archive integrity passes (2.67 s); the existing incomplete-
description negative remains green (1.67 s). The whole archive was not run.

An extra modern native line gate was explored during development. It rejects
both the historical accepted SVG (line loss 0.5641) and current font rendering;
that additional gate is not part of the existing archive contract. Font-contour
experiments were discarded. No existing quality threshold or test was relaxed.
The new tests keep the established archive contract and additionally check both
renderers and the explicit semantics/axis. Native line-quality investigation
remains separate from this description correction.

Only the new tests/test_ac0724_archive_descriptions.py belongs to manual new;
existing archive and old negative tests remain rest. The aggregate failure entry
is not removed: the other six archive cases still require their own work.
Linux sequential L/M/S proof is pending at commit time. No main merge.
