# X679: author eQASC dev source identity and chain overlap

The [10:00 scan](research-scans/2027-01-02-1000.md) identified the author
archive. Before any data read, freeze this source-only qualification.
Download only author dev JSON, Drive file 1lllyoJLza2k5k8AlDVxJFHSl_pJRzFQb,
43,165,604 bytes from the public folder metadata. Independent second
download must match byte SHA256; do not substitute the HF mirror.
Expected 926 unique dev question IDs matching pinned QASC validation.
Parse strict JSON; inspect only row IDs globally. For the 12 previously
graded X677 qualification IDs, compare exact question, answer option set,
publisher answer (against the already frozen X678 score), and unordered
original two facts. Count exact source matches and exact retrieved
correct-answer-chain matches. Record normalized matches separately as
diagnostics, not equivalence. For an exact retrieved match, record
whether non-null turk_label metadata exists, never its values. The
author reader prioritizes the QASC gold-chain default over raw judgment;
a leaderboard label alone cannot establish genuine crowd annotation.

No reading annotation values, combinedfact, train/test or reserved row
content; the incoming dev JSON necessarily contains them but only
selected fields are inspected, no raw text or labels published.
Gate: pinned-size two-download identity, unique complete ID roster,
all 12 selected IDs accounted for, verified frozen source and score,
six synthetic corruptions detected. No minimum matching-chain count.
Source archive reuse remains subject to license verification; no
operational claim. 120 CPU seconds, 120 MB network, no paid compute.
