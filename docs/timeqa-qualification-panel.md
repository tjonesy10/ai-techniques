# X658 — bounded TimeQA qualification panel

Using the unchanged X657 pinned input identities and document split, select
six easy and six hard human-paraphrased questions from qualification groups
only (hash parity zero). Source order is not a selection signal. Require a
four-digit year literal in the question, at most 1,200 context words and
at most 40 question words. Rank each mode by normalized document hash,
then normalized question hash, then hashed idx. Select easy first and hard
second, without ever repeating a document. No answers, offsets,
target counts or answer-derived features are used to select records.
If either cohort cannot reach six, preserve the shortfall; do not loosen
the bounds. Output hashes, word counts, mode, and selected years only.
Do not publish upstream text or target strings. Repeated execution must
produce the identical manifest. Six gates: pinned byte identity, exact X657
cohort membership, six per mode, unique documents, all bounds, no reserve
document. Four synthetic regressions must pass. Budget 120 CPU seconds per
run. This is input qualification, not evaluation: a separate protocol must
check publisher answer alignment, distinguish ambiguous/unanswerable
inputs and assess actual prompt token lengths without replacing selected
items or consulting reserve records.
