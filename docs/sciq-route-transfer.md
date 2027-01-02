# X667: natural-coverage SciQ route transfer admission

X666's measured savings used a deliberately balanced, already scored 12-row
panel. Before more model inference, test whether the same literal rule merits
transfer without selecting for literal coverage. Reuse the exact pinned
[source and normalization contract](sciq-evidence-routing.md), not another
split or a tuned matcher. Exclude every normalized question or support shared
with any X664 development row (including X666 repeats). Among eligible
remaining rows, greedily retain the ascending canonical SHA256 order
(tiebreak original row index) with unique normalized questions and supports.
First 48 retained rows become a separate future model assessment panel; the
rest form a label-audited diagnostic population. Keep all 48 regardless of
literal coverage; no replacement, no assessment labels accessed for grading.
The source internally encodes correct and distractor columns; blind preparation
only uses unordered alternatives, not correctness. No claim of pretraining
contamination resistance or real-world representativeness.

Freeze the roster and literal predictions (row ID, content/prompt hashes,
option indices, cohort, literal mask only) before grading the diagnostic
population. Compare unchanged unique-literal rule to hold-all in diagnostic
population: count correct releases, wrong releases, holds, and natural
coverage; break wrong cases into option-token length 1 versus >=2, only as
descriptive errors. No tuning using assessment labels. Primary decision:
qualify literal as an unconditional release route only if zero wrong releases
and at least 20 correct diagnostic releases. Otherwise reject unconditional
release and retain literal as an advisory feature; test direct one-loop and
fixed routing in the separate panel as descriptive comparisons only, with
independent acceptance before release. Explicitly report lack of model scores
and that assessing option matching from the same source is not a general
authority verifier.

Integrity gates: pinned bytes/shape; exact X664 reconstruction; >=48 fresh
distinct rows and nonempty diagnostic; no cross-cohort question/support
overlap; exact replay; independent algorithmic recount using a sliding
sequence comparison rather than substring matching. Test missing/duplicate
source IDs, overlap, multiword boundary and selection independent of label
permutation. Same author audit is not independent review. 120s per stage,
CPU only, no paid compute, power, raw source text or operational releases.
