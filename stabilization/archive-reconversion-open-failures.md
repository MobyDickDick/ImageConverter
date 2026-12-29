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


## GE1003_L neutral-rim correction

PR head 627302af8 currently has 98 green checks and the archive aggregate still
running. GE1003_L is the next explicitly requested known archive failure. The
single protected archive CLI reproduces missing_svg under Windows (10.17 s),
matching the earlier Linux semantic rejection. Its only scoped paint claim is
a gray disk rim. The measured JPEG rim median is BGR [150,152,153], a channel
spread of three, above the unchanged two-level gray-family tolerance.

The existing neutral-disk checkmark model now projects the measured rim median
to its mean brightness on all three channels. Only the disk rim is affected;
green mark colors, shadow, gradient estimates, geometry and search policy stay
unchanged. There are no image IDs or reference values in the implementation.
No description or validator threshold was changed.

New single-case archive CLI regression: Windows 1 passed in 12.26 s, 130/4096
renders, two native registration events, zero blocked reference reads, selected
rim channel spread zero. Fresh output passes current description assertions,
independent gray-rim check and both renderers' established quality gates, with
historical image/SVG hashes preserved. Existing native GE1003_L holdout also
passes separately in 1.23 s. Existing adaptive native scheduling/progress and
image limits are unchanged; a strict 240-second test watchdog bounds hangs.
Dedicated Linux single check is pending at commit time.

Manual new now contains only tests/test_ge1003_archive_runtime.py. Previously
added AC0724 tests and the existing checkmark tests are rest. No matching failed
GE1003_L cycle-history entry exists; the aggregate failure is retained because
other archive cases remain open. No complete local archive run and no main merge.


## AC0813_L explicit half-turn correction

Current PR head 8f2cd1303 has 98 green checks with the archive aggregate still
running. AC0813_L is the next explicitly requested last-known failure. Its
standard archive case is reproduced individually, retaining all 45 standard
input images as donor context while processing only AC0813_L. Original Windows
single test: missing_svg, 5.01 s. The earlier full CI reported broken vertical
symmetry; the isolated path exposes a wrong inherited attachment direction.

Diagnostic capture establishes two linked defects. A legacy description
heuristic maps the earlier "Griff nach unten" to an extra rightward arm even
when a following positive "Geometrische Variante: 180 Grad gedreht" requests
the upper connector. Its native final SVG had a rightward arm. Meanwhile the
scene relation compiler retained the pre-rotation downward attachment.

A shared bounded prose helper now locates an explicit positive half-turn
variant outside quoted labels. Connector selection recognizes the resulting
upper handle and suppresses the legacy extra horizontal heuristic. Attachment
claims whose source evidence precedes that directive rotate by pi, preserving
axial relationships; later claims retain their stated final direction. Negated
and quoted directives do not act as transformations. There are no catalogue
IDs in this implementation, and strict axis/direction validation is unchanged.

The archive recheck helper gains an optional single-variant mode: all donor
inputs remain available, only the requested variant is converted and reported.
Its default full-archive selection, budgets and behavior are unchanged. The
single child has a 180-second hang bound under the original 120-second maximum
image policy; no full local archive campaign was started.

Final Windows AC0813_L single test: 1 passed in 9.40 s, 188/4096 renders, 44 real
full-scene validations, satisfactory stop, exact zero-pixel handle-axis error.
Both renderers pass the unchanged archive pixel threshold. Original image/SVG
hashes and donor images remain intact. The focused direction/negation guard
passes in 2.27 s; existing AC0813 top-connector parser guard passes in 1.91 s.
Only the new tests/test_ac0813_archive_runtime.py belongs to manual new. Linux
single-case evidence is pending at commit time. The aggregate failure entry
remains because AC0813_M, AC0836_L/S and AC0838_M require separate verification
or correction. No main merge.


## AC0813_M independent confirmation of the half-turn repair

At current PR head 3e015a79f, the complete new CI is still running (5 successful,
92 pending at initial inspection). The user explicitly selected AC0813_M next.
The prior half-turn correction already repairs the medium variant: no further
production changes are needed. Add a distinct medium single regression using
the same strict assertions as L through a shared test helper; preserve L's node
and all existing predicates.

Windows medium single: 1 passed in 8.06 s, exactly one converted/reported case,
45 donor images retained, 152/4096 renders, 27 real full-scene validations,
satisfactory stop, exact zero-pixel vertical axis error. Both renderers pass
the unchanged archive threshold; historical image/SVG hashes are unchanged.
The inherited half-turn production fix and adaptive image policy are unchanged.
A dedicated Linux medium single check is pending at commit time.

Manual new contains only the newly added medium test function, not the mixed
existing module. The large case and direction guard remain rest. No aggregate
failure entry is removed: AC0836_L/S and AC0838_M remain separately open. This
commit is regression evidence for M, not an additional product algorithm or a
claim that the whole archive passed. No main merge.


## AC0836_L one lower handle and inherited rim contract

The user explicitly selected AC0836_L next. Initial PR inspection at ba3cc21b9
showed 14 successful checks, 84 pending and no new completed failure. The prior
archive failure was a two-line inventory against one described handle. The
single standard-mode CLI reproduces missing_svg on Windows (16.55 s) with all
45 standard donor images retained; its semantic elements include both a lower
vertical handle and an erroneous horizontal right connector.

The phrase "senkrechtem Griff nach unten" now activates the existing vertical
precedence rule. Quoted/negated phrases do not create a handle, and an earlier
handle followed by the explicit half-turn remains an upper handle. No inventory
or symmetry tolerance is relaxed. The existing native short-label fitter can
handle this explicitly attached lower stem without requiring the alias child
to repeat the word "Rand". For the original reference image only, its effective
session paint claims also preserve the parent's explicitly gray rim. Detached
short-label admission rules remain unchanged. No image identifiers or catalogue
values were added to production code.

Final Windows real archive single: 1 passed in 38.72 s. It exports exactly one
case in its original standard context, checks VOC and exactly one lower handle,
validates both the raw and inherited full description, checks the unmodified
archive quality threshold with both renderers, and preserves historical hashes.
The process stops satisfactorily with real full-scene validations, exact zero
axis error and its original 4096-render allowance. The focused direction guard
passes in 1.70 s; the previously fixed AC0835_L native short-label guard remains
green separately (30.49 s). Dedicated Linux AC0836_L proof pending at commit.

Only tests/test_ac0836_archive_runtime.py is manual new (a wholly new module).
Existing tests are rest. No aggregate failure is removed, since AC0836_S and
AC0838_M remain separately open. No full local archive run and no main merge.


## AC0836_S confirmation before AC0838_M

The user requested both remaining cases, still sequentially. First isolate
AC0836_S with the same complete standard context and strict assertions as L.
The preceding production repair already works for S; no product code changed.
Windows small single: 1 passed in 38.56 s, correct VOC, exactly one centered
lower handle, both renderers' unchanged archive threshold, raw and inherited
gray-rim contract, satisfactory full-scene validation and historical hashes.
The existing large-case node is retained via a shared test helper. Manual new
contains only the new small function in the existing mixed module. Dedicated
Linux small-case proof pending at commit. AC0838_M has not been started yet;
main remains unchanged.


## AC0838_M upper-handle repair

AC0836_S dedicated Linux single passed in 22.79 s (run 52375263498).
The next M case reproduced an erroneous right-hand attachment: the relative
phrase "gegenüberliegende Drehlage" was classified as an absolute right arm.
It now expresses a half-turn. The intermediate single run exported the
historical-quality draft but still had zero full-scene validations; this was
not a satisfactory completion and the strict regression was retained.

The native short-label disk fitter now supports an upper stem. Admission
requires the effective inherited contract to bind exactly one circle, line
and text, with upward attached direction claims. Additional directionless
attachment evidence cannot veto the same bound pair; conflicting explicit
directions cannot enter this model. Circle evidence excludes the upper stem;
the stem must remain centered, continuous and rectangular. Label pose stays
upright. Existing render budgets and quality requirements remain unchanged.

Windows AC0838_M single: 1 passed in 36.52 s; 2020/4096 renders; 12 full-scene
validations; satisfactory completion; exactly zero axis error; 45 standard
donor images. Both renderers, raw and inherited semantic contracts and
historical source hashes pass. The existing lower-handle CLI regression
passes separately in 35.98 s; the existing direction guard passes in 1.34 s.
Dedicated Linux single proof pending.

Tests, CI, commits and pushes were expressly reauthorized for this iteration.
Manual new selects only the new AC0838_M node; existing nodes belong to rest.
No aggregate failure entry is cleared and main remains unchanged.


## AC0920_S render exhaustion after the VOC fixes

Complete current-head CI at b6aa14761: 103 successful checks, 7 skipped and
one failed extended shard. All nine previously isolated cases now pass in the
complete archive. Three different semantic-only cases lack SVG output:
AC0920_S, AC0921_M and GE0001_1_S. This task addresses AC0920_S only; the
other two are not individually checked or claimed fixed. Evidence: run
52377821664, job 162010496557, pytest-extended-6 artifact 18089251294.

AC0920_S Linux log reaches all 4096 renders during single-letter disk fitting.
The native candidate passes local pixel quality, but model selection can no
longer render its saved SVG. Legacy validation then receives zero remaining
budget and raises validation_time_budget_exceeded at round_start. This is
render exhaustion, not a requirement to reconstruct an impossible image.

Add an opt-in finalization_renders allowance to native registration (default
zero). Single-letter disks reserve 12 renders inside the existing image
budget for glyph rechecks, model selection and export. No fresh image budget,
new deadline or relaxed semantic/pixel threshold is introduced. Unrelated
models retain their existing default registration behavior.

The exact ordinary Windows single passes in 37.72 s (2071/4096 renders,
20 full-scene validations, satisfactory). A real AC0920_S CLI single with a
512-render allowance deterministically reproduces missing_svg without the
reserve (15.59 s); with the reserve it passes in 19.44 s. That constrained
case is an archive-quality draft, not full-scene certification; its SVG,
semantic assertions and both renderers meet the unchanged archive contract.
Its native model reaches selection instead of render_unavailable. The
existing progress/renderer-speed regression passes separately in 0.88 s.

The new module alone is manual new; existing tests remain rest. The aggregate
failure entry remains because two cases still need investigation. Dedicated
Linux verification is pending at commit; no full local archive run, no main
merge. User authorization expressly permits this iteration's tests and push.


## AC0921_M independent verification

At task start PR #2160 still points to 0e54f64fc. AC0920_S Linux normal
single passes in 17.23 s and its render-limit guard passes in 3.89 s (run
52391442842, job 162056736326). Other current-head checks are still running;
no completed current-head failure is available yet. The explicitly requested
AC0921_M remains a failed case in the previous complete archive evidence.

That earlier Linux AC0921_M log reaches all 4096 renders. Native local
quality passes (normalized MSE .003116), but selection reports
render_unavailable; fallback raises missing_related_objects. Thus the same
single-letter registration finalization defect applies. Its production
repair is already present in 0e54f64fc; this task makes no additional product
change and does not modify descriptions, archive images, SVGs or thresholds.

Add an independent AC0921_M CLI regression, reusing the Q archive assertions
with a selected variant while retaining the existing small-Q test nodes.
Check one real conversion, no reference SVG reads, correct Q, raw semantic
contract, exactly one bottom handle, zero axis offset and both renderers'
unchanged archive threshold. Windows: 1 passed in 42.99 s; 2541/4096 renders
per attempt. Two quality retries remain archive-quality drafts with zero
full-scene validations; this is not a full-scene certification claim.

Only the wholly new AC0921 test module is manual new. The reused existing
helper/test module is rest. The aggregate failed entry remains pending the
full archive and GE0001_1_S; no full local archive run or main merge.
The existing small-Q render-limit guard passes separately in 19.86 s after
helper reuse. Dedicated AC0921_M Linux proof is pending at commit.


## GE0001_1_S warning-disk render reserve

At task start PR #2160 head 76e90e7f8 has CI in progress, with no completed
failure yet. Its dedicated AC0921_M Linux single subsequently passes in
21.14 s (run 52392955592, job 162061885238). GE0001_1_S is the remaining
failed case from the prior complete archive evidence at b6aa14761.

The earlier Linux warning model uses all 4096 renders, despite local pixel
quality passing (normalized MSE .001299). Model selection then cannot render
the serialized candidate; the batch records render_failure and no SVG.
Enable the existing opt-in 12-render finalization reserve for warning disks.
This only divides the existing image allowance; no search budget, timeout,
source description, historical asset, semantic or quality gate is changed.

New real CLI regression for exactly GE0001_1_S, semantic-only, reference SVG
reads forbidden. Check archive acceptance, unchanged source hashes, mandatory
language assertions, native warning topology and both independent renderers.
A second single exercises the same case with 512 renders: original behavior
fails missing_svg in 13.23 s; with the repair it passes in 15.26 s and exports
at 502/512 renders. Ordinary 4096-render single passes in 41.63 s using 2316
renders. Both results remain archive-quality drafts (zero full-scene
validations); this is not a full-scene certification claim. The existing
standalone catalog test for this exact small image passes separately in
5.98 s. No unrelated archive case is tested in this task.

Only the wholly new GE0001 archive module is manual new; existing warning
runtime tests belong to rest. The aggregate failed entry is retained until
a fresh complete archive verifies every case. Dedicated Linux singles are
pending at commit. No full local archive run or main merge.


## CI result pattern and AC0838_M selection regression

The user asked whether two tests alternately break each other. Available
completed CI shows a recurring AC0838_M failure, but not a demonstrated
pair of mutually incompatible tests:

| Head | Observed result |
| --- | --- |
| b6aa14761 | AC0838 dedicated single and extended shard 4 green; archive aggregate red for AC0920_S, AC0921_M, GE0001_1_S |
| 0e54f64fc | AC0920 normal and cap singles green; complete CI cancelled by following push |
| 76e90e7f8 | AC0921 and AC0920 dedicated singles green; complete CI cancelled by following push |
| 427c9dcab | 98 checks green, 7 skipped, one failure: AC0838_M in extended shard 4; archive aggregate now green |

Do not treat cancelled runs as green or as regressions. ShortLabelDisk and
the AC0838 test had no code changes between b6aa14761 and 427c9dcab. Thus
these snapshots do not support a claim that fixing Q/warning symbols directly
broke the VOC geometry. They do show that an isolated successful run was
insufficient evidence that the model comparison was stable in a full run.

Exact evidence: run 52393726946, job 162064671535, artifact 18091164821.
The failed AC0838 attempt already validated eight complete-scene candidates.
It eventually returned separate_400 (MAE 5.68), which passes pixel quality
but fails full vector quality. The native_700 candidate (MAE 6.957619) passes
full vector quality. Both serialized CI candidates reproduce this ranking
fault under Windows. The old comparison considered pixel acceptance and
then MAE, allowing the lower-error draft to displace the full-scene winner.
Cooperative search completion/budget order can therefore expose an existing
fault without changes to the symbol's own fitter. This is a selection issue,
not evidence that the test's geometry is impossible.

Compare full vector quality when choosing a short-label model for the bound
original image; retain the existing local pixel comparison for intermediate
and standalone fits. Acceptance wins before MAE in either arrival order.
No threshold, retry assertion, timeout, budget or source asset is relaxed.
The recorded-candidate ranking regression is red before the correction
(1.85 s) and green after it (1.96 s). The unchanged strict AC0838_M single
passes in 36.83 s (2172/4096 renders, 12 full-scene validations, zero axis
error); no second search attempt is permitted by that test. The related
AC0836_L bottom-handle single passes separately in 34.85 s.

Manual new selects only the wholly new ranking regression module. Existing
AC0838 and related bottom-handle tests remain rest. Recorded candidate SVGs
include their CI provenance. Full current-head CI, including the previously
fluctuating shard, must still complete before any main merge.


## Cancelled checkout retry and one large flame progress case

Waited for workflow 52484349288 to complete before retrying only cancelled
job clipped-rectangular-gradient-parent (old job 162366493181). GitHub had
blocked retry while other shards were active. Retry job 162399963652 ran
all checks successfully on unchanged head 620a16468, including both extra
cohort cases. The original cancellation occurred during checkout, before
any tests; its log does not establish who cancelled it.

The last completing extended shard exposes four flame runtime failures:
resolution/palette [2-2-#705028] and subpixel probes 08, 11, 12. Scope this
change to exactly the first case. Evidence: run 52484349288, job
162366493445, artifact 18133545652. JUnit durations are respectively 30.002,
30.001, 30.001 and 30.001 seconds. The Unix default alarm raises the test
harness timeout inside rendering, whose broad exception handling converts
it to a generic SVG render failure. Windows, without SIGALRM, completes the
unchanged first case successfully in 131.17 s. This is a harness-budget
failure, not a demonstrated invalid flame geometry.

Apply the existing progress_bounded_flame_registration fixture to only
[2-2-#705028], via its parameter marker: strict outer cap 240 s and failure
at 30 s without a relative objective gain of at least 1 percent. This keeps
the original raster, shape, error and evaluation-count assertions unchanged.
The corrected Windows single passes in 93.65 s, recording 48 meaningful
measurements over 92.078 fit seconds. No product renderer or global timeout
rule is changed. The other three cases remain explicitly unaddressed.

No new test case: manual new is empty; this existing parameter belongs to
rest. Dedicated Linux proof for exactly this parameter is prepared. No main
merge and no full local suite. The completed checkout retry is recorded
before pushing, so the new head cannot cancel that successful rerun.


## Flame subpixel probe_08 progress budget

At task start a420f7ec4 current-head CI is running with no completed failure.
The preceding large independent flame Linux single subsequently passes in
run 52495213174, job 162403054025. Only the explicitly requested probe_08 is
addressed here; probes 11 and 12 remain pending.

Existing complete-CI evidence at 620a16468 records probe_08 failing at exactly
30.001 s (job 162366493445, artifact 18133545652), with the Unix alarm masked
as an SVG render failure. Select only probe_08 in the existing fixture marker
alongside the already selected probe_14: strict outer cap 240 s, fail after
30 s without a relative objective improvement of at least 1 percent.
The fitter, source variation and all quality/geometry/evaluation assertions
are unchanged. This is no blanket increase of the suite's timeout.

Windows exact probe_08 single: 1 passed in 23.01 s; 65 meaningful measurements,
22.484 fit seconds. Add a dedicated Linux workflow for exactly this node,
which rejects skipped, failed or missing proof and checks the progress
properties. No new test cases were introduced, so manual new remains empty
and this existing parameter belongs to rest. No other probe is run or changed.
The individual failed display entry can be removed, but remaining failures
and aggregate CI are still pending. main is unchanged.


## Flame subpixel probe_11 progress budget

At task start PR #2160 head 13f16a994 has 108 successful check results, eight
running and one failed full-heavy-conversion-suite. The latter is
`tests/test_image_composite_converter.py::test_parse_description_manual_review_clears_default_label_for_unclassified_sia_symbol`
(job 162429827721): placeholder description AC0561_sia_S raises
SimilarityReferenceError. Record it, but do not change it in this task.
The preceding probe_08 Linux single passes in 36.25 s (run 52495584121,
job 162404290412).

Scope this task to explicitly requested probe_11, previously failed at
30.001 s in the complete Linux shard (job 162366493445, artifact
18133545652). Add only probe_11 to the existing progress fixture's parameter
selection: fail after 30 s without at least 1 percent meaningful objective
improvement, strict outer cap 240 s. No fitter, description, source SVG,
semantic/quality assertion or evaluation-count requirement changes.

Exact Windows probe_11 single: 1 passed in 28.87 s, with 63 meaningful
measurements over 25.453 fit seconds. Dedicated Linux workflow runs exactly
this node and verifies the progress proof. This is an adjusted existing
case, not a new test: manual new remains empty and the parameter is rest.
probe_12 and the unclassified-symbol description failure remain separate
open tasks. No full local suite and no main merge.


## Flame subpixel probe_12 progress budget

At task start PR #2160 head 0f70e7fd2 has its current-head CI still running
(no newly completed failure). The preceding probe_11 Linux single finishes
green in 22.86 s (run 52503823246, job 162432205598).

Address only requested probe_12, previously failed at exactly 30.001 s in
complete Linux evidence (job 162366493445, artifact 18133545652). Add only
probe_12 to the existing progress-bounded parameter selection: strict outer
240-second cap, failure after 30 s without at least 1 percent meaningful
objective improvement. Retain the original fitter, input variation, raster
quality, semantics, error bound and evaluation-count assertions unchanged.

Exact Windows probe_12 single: 1 passed in 67.94 s, 56 meaningful
measurements, 67.015 fit seconds. The fit makes progress beyond the former
blanket 30-second cutoff. Prepare a dedicated Linux workflow for exactly
this node with strict JUnit/progress proof. This is an existing case, so
manual new remains empty and probe_12 belongs to rest.

No other case is modified or tested. The previously identified placeholder
classification failure for AC0561_sia_S remains open; current-head complete
CI and probe_12 Linux proof are pending. No full local suite or main merge.


## AC0561_sia_S obsolete review expectation

At task start 89529a783 CI is still running. probe_12 dedicated Linux single
subsequently passes in 23.03 s (run 52504293295, job 162433831316).
The previously reported heavy-suite failure is the existing unclassified
SIA description test (job 162429827721, run 52495592811).

The real catalog explicitly describes AC0561_sia_S as an unclassified
placeholder without final family assignment. The strict similarity resolver
already rejects such placeholders, including ones that mention circle or
handle hints. Existing test_catalog_description_sources and
test_adaptive_catalogue require this rejection rather than fabricated
geometry. The old heavy test nevertheless allowed auto/manual_review and
even default M. Its exception is correct current behavior; its expected
return value is obsolete. Do not bypass the resolver or invent a catalog
classification to make that expectation pass.

Rename and update this existing regression to require the explicit
SimilarityReferenceError for the real catalog input before any default
label is returned. The product code, catalogs, image and conversion behavior
are unchanged; the missing domain description remains unresolved. This
corrects a contradictory test, not the catalog's actual domain knowledge.

The first local invocation skipped because the heavy marker is opt-in;
this was not treated as green. With RUN_HEAVY_CONVERSION_TESTS=1 the original
single reproduces the GitHub failure in 1.93 s, and the corrected single
passes in 3.15 s. Existing adaptive placeholder rejection guard passes
separately in .92 s. Dedicated Linux workflow enables the marker and rejects
skipped/missing evidence. Adjusted existing node is rest; manual new stays
empty. Only this reported test is changed. No full local suite or main merge.


## User-requested deferral of complex flame image checks

At head 30d202d4a the complete CI has 98 successful checks, 7 skipped and
one failed extended shard: a different flame palette case [1-4-#27457b].
No non-flame red test is available to repair. The user explicitly requested
removing the complex flame symbol from tests instead of continuing its
individual reconversion fixes. This is a scope deferral, not an image fix.

Defer the direct runtime module, embedded native flame case, all four flame
archive cases and the frozen catalogue flame entry. Report deferred cases
separately from attempted/passed cases. Disable automatic and manual jobs in
all seven dedicated flame workflows. Preserve product fitters, original
assets and frozen manifests. Parser-only checks remain enabled.

Three new policy checks are added to the existing partitioned archive module
rather than creating a file that would shift the suite's shard assignment.
They passed separately (0.60, 1.38 and 1.11 seconds), as did existing archive
and catalogue regression guards (.45 and .15 seconds). Direct and embedded
flame exclusions were separately confirmed as skipped, not passed.
Details and conditions for future resumption: [deferred-flame-tests.md](deferred-flame-tests.md).
Only these new functions enter manual new; other existing tests stay rest.
Full new-head CI remains pending. main is unchanged.
