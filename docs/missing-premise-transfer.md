# X285: external transfer of cheap missing-premise detector

Primary paper Sun et al., *Benchmarking Hallucination in Large Language
Models based on Unanswerable Math Word Problem*, arXiv:2403.03558v1
(alphaXiv raw text reviewed). Author repo Yuki-Asuuna/UMWP, commit
1b3ae0fae01a6c6f178361c716bbb4f7d7d54c3c, actual file
data/StandardDataset.jsonl (README link incorrectly omits l), SHA256
e8840e8383357238a08e9c5028e4758ceceb369e1db31c64678b0f851c9c9e73.
Dataset license CC-BY-SA-4.0 declared in README. 5,200 source records,
unique IDs, 2,600 author-labeled answerable and 2,600 unanswerable,
exactly one source link for every unanswerable, each original linked once,
same source name. No published source text or source answers in our repo.

Hypothesis: X283 lexical classifier transfers to independent UMWP source
pairs, rather than only recognizing MPB rewrite artifacts. Freeze exact
X283 training data, two pipelines and thresholds (style .40, lexical .50).
Recreate models with same scikit-learn version, one BLAS/OMP thread and
train set, then verify all frozen X283 validation and heldout scores within
1e-10 and classes exact before external inference. Pin X283 receipt archive
SHA256 a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0.
No model selection or threshold adaptation using UMWP. Fail if reconstruction
does not match. No persisted model needed.

Build 2,600 two-member matched groups from author relevant_ids; check
identities, labels, one-to-one links and source. Exclude whole pair if
either text exactly matches any MPB original or modified text after
casefold and stripping characters outside ASCII a-z0-9. Report exclusion
count. Structural census before registration observed zero normalized
matches and 5,190 distinct raw trimmed source texts; retain repeated texts
as source-supplied, no claim of semantic deduplication, report duplicate
count, no overlap with training based on this normalization only.
Classify from standalone source question text alone (outer whitespace
stripped); no paired text, source/category/label or answers in prediction
input. Unanswerable category 1 = key information missing; 2 = ambiguous
key information; 3–5 broader invalidity. Primary all 2,600 matched pairs;
also report category and source-level strata plus categories 1+2 combined.
No training on UMWP. Metrics: paired both exact, balanced accuracy,
false answer and hold counts, thresholds, CPU/wall fit and scoring/model
bytes, source counts, difference from MPB heldout. Fixed 0.5 and calibrated
threshold arms, primary calibrated vs calibrated. Always answer/hold and
random expectation. Adoption gate lexical improves pair-correct by ≥10
percentage points over style calibrated, no more false answers, ≥90%
unanswerable held, ≥80% originals allowed; scope is diagnostic only,
not actual answer correctness or general uncertainty. No paid compute,
no power. Independent audit reconstructs source pairs, exclusion rule,
all label/score/threshold receipts, metrics/source/category and gate;
deliberate altered label, source, link, duplicate, missing row and invalid
score controls. Source labels not independently semantically verified.

Reproduce `python -m tools.x285_mpb_transfer --mpb /tmp/mpb-pinned/MPB.parquet
--source /tmp/umwp-pinned/StandardDataset.jsonl --output /tmp/x285` then
`python -m tools.x285_mpb_transfer_audit --mpb ... --source ... --output ...`.
