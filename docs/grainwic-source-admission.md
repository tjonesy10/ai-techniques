# X572: source qualification for learned lexical-sense specialization

A fresh text task where inputs require contextual meaning, unlike
known-identifier dispatch or exact patch operators. No tuning on
evaluation-only releases. See [paper](https://arxiv.org/abs/2609.20593v1)
and [pinned dataset card](https://huggingface.co/datasets/cardiffnlp/GrainWiC/tree/c0eae8a9555a11cba7c6c9fa6420ce21876cc7de).
Publisher CC BY-SA 4.0 and WordNet terms for fine source; coarse source
derived from CoarseWSD-20. Do not redistribute raw rows. Original WiC
declares noncommercial terms; no use of that source in X572.

## Freeze before data acquisition

Admit the following two inert JSONL objects from pinned repository
revision c0eae8a9555a11cba7c6c9fa6420ce21876cc7de. Check length
and Git blob SHA1 (header blob SPACE length NUL plus bytes).
No source code, inference, gold-definition or label analysis.
The dataset card describes one duplicate coarse pair and an invalid
coarse target offset; report, do not silently repair.

| Path under data/ | Bytes | Git blob |
|---|---:|---|
| coarse_grained/test.jsonl | 1270333 | 172a0403dcdb8f9d070c517ccd2fe9f8c8f1323c |
| fine_grained/test.jsonl | 354287 | e4b6f1c7ba7ab703ca773564754ff4ae1a2ddb86 |

Parse JSON strictly (duplicate keys reject file, nonfinite values
reject). Use only ID if present, word, sentence1, sentence2 and
coarse target_index. Exclude any structural row with empty word or
sentence, invalid coarse index or index pointing at a different
normalized word; record these descriptively. Do not read labels or
definitions for grouping or selection. Normalize NFKC, casefold and
collapse whitespace for exposure identities, not meaning. Keep exact
source hash. Reversed sentence pairs under same lemma are duplicates;
unique candidates are first source order eligible pair by normalized
lemma and unordered normalized contexts. Group examples when same
lemma OR any normalized sentence is shared (even across lemmas and
the two configurations). Cross-config graph plus per-config group
statistics. Frozen hash parity split of normalized row pair key is
only an exposure diagnostic, never a training split.

Designate up to 32 fine-grained competence candidates by ordering
all distinct components by SHA256("X572-qual-"+minimum canonical
pair key), choosing first source-order fine member in each; next
32 components similarly designate assessment candidates. If less than
64 fine-containing components, stop and report. Save only IDs/source
row indices and hashes, not raw text/definitions/labels. No use of
assessment outcomes in later selection; group isolation reduces
exact exposure but not pretraining contamination or semantic leakage.
Separate future preregistration will lock prompts/score and define
a baseline competence threshold before opening either cohort labels.

Independent audit: pairwise graph/BFS on the projected eligible rows
rather than inverted-index union, recompute keys with independent
code; exact groups, overlap, exclusions, candidate IDs, and each
source digest. Six gates: 1 pinned lengths and Git blob IDs; 2 strict
schema/duplicate quarantine and all publisher row counts; 3 exact
independent component sets; 4 both fine cohorts of 32 and zero
component overlap; 5 six malformed controls rejected; 6 reverse
input order reproduces canonical source-order output and <=120s wall.
Record source/admission CPU/wall/RSS, independent audit CPU, and
failures; no model outcome or deployment claim.

## If source admission succeeds

Next bounded test: actual Dory at one and two loops on competence
cohort, constrained same/different output, paired sentence swapping,
balanced response wording; compare frozen cheap lexical overlap and
majority/random, and separate source-specified sense granularity.
For later inventory-conditioned treatment, fetch independently the
entire relevant WordNet sense inventory and randomize candidate order;
never provide the *gold* selected definitions as if inferred. An exact
two-source sense-ID comparison is an oracle or verified computation,
not learned semantic resolution. Candidate missing or inconsistent
labels require a hold. Use no evaluation labels for tuning model/prompt,
stop before any weight change if competence is absent, and measure total
CPU/correct, setup and retries. Subsequent assessment cohort remains
unopened until a separate frozen protocol. This admits a source for
a genuinely learned specialist; publication still requires evidence
and explicit granularity, not model confidence alone.
