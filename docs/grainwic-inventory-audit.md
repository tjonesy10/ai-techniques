# X574: candidate sense inventory leakage audit

GrainWiC fine was constructed from WordNet 3.1 noun/verb usage examples
([paper section 4.2](https://arxiv.org/html/2609.20593v1)). An external
download of WordNet is not independent of this benchmark's origin.
Providing full glosses may reveal the actual test sentences in their
correct sense entries. Test that failure mode before any model receives
candidate text. This is a source-admission diagnostic, not a new model
test or proof of semantics.

Use Princeton's [3.1 dictionary archive](https://wordnetcode.princeton.edu/wn3.1.dict.tar.gz)
listed in its [official directory](https://wordnetcode.princeton.edu/).
Observe archive SHA256 and member SHA256/length; check version and
copyright header and [license](https://wordnet.princeton.edu/license-and-commercial-use).
Read only regular members data.noun, data.verb, index.noun, index.verb,
index.sense; no extraction or executable code; bound 40 MiB/member and
100 MiB total. Source GrainWiC fine pin and selected() from X573, only
32 previously used qualification rows, never use labels or benchmark
definitions, never inspect assessment contents. All original target
lemmas normalized lowercase with space-to-underscore; no morphology
guess or narrowing to a chosen POS. Complete noun and verb inventory
from both index files, resolve offsets and verify lemma membership
against records. Crosscheck all returned synsets with independent
index.sense parse and full data scan by lemma. No silently dropped
entries. A missing lemma or inconsistent index holds the row.

Measure per sentence whether its NFKC/casefold word-token sequence
matches an entire quoted example in any candidate gloss; track single
and multiple matching synset IDs separately. Candidate inventory also
produce definition-only text by retaining the portion before first
double quote, stripping trailing semicolon and whitespace. Conservative
diagnostic: any exact normalized sentence token sequence as a
contiguous span in any retained definition blocks admission for that
row. Compare all full glosses and stripped definitions for exact
token-subsequence matches. Report only counts, offsets and hashed
bindings, not text, gold labels, definitions or example-derived sense
answers. Do not score even the example-match shortcut. A sentence
copied into a candidate is exposure, not semantic recognition.
Definition-only evidence still shares origin; absence of exact overlap
does not imply independent reasoning, lack of paraphrases or
pretraining contamination.

Audit separately via full dictionary scans and index.sense membership,
regex/token versus exact normalized substring with boundary checks.
Six gates: pinned source and version; exact 32 qualification IDs and
no assessment; all candidates crosschecked across data/index/sense
index; complete per-row exposure diagnostics; reject four mutations
(missing candidate, wrong offset, stale source hash, changed overlap);
deterministic replay reversing qualification order, no labels read.
No adoption threshold: if any full gloss exposes a sentence do not
provide full glosses in subsequent experiments. Even stripped glosses
may be used only as a shared-origin diagnostic; require a different
independently annotated non-WordNet-example text source for a genuine
competence or held-out claim. Max 120s acquisition/member and 120s
local per process, CPU/wall/RSS recorded. Do not download models.
