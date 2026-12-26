# X283: inexpensive detection of missing premises from text

Source: Tong et al., *Ask, Condition or Abstain* (arXiv:2608.16554v2,
alphaXiv raw text reviewed), pinned Hugging Face
ant-intl/MPB_Missing-Premise-Benchmark revision
5465d36698e82d980c3886685a944c5976e8348d, MPB.parquet SHA256
d40da56d024a93fbfd8c71e5b5482ec756675105e49cbea71019dc7b00760ce2.
Card declares Apache-2.0. Authors report 274 human-verified paired original
and perturbed problems. Actual fields extra_info.original_problem and
extra_info.problem are present for all 274, all 274 source labels UNCERTAIN.
This external pair-based diagnostic is NOT their five-way Behavior Score,
not proof of true semantic uncertainty, not reproduction of ACA-RL, and
does not measure the accuracy of an actual answer or clarification.

Use all 274 pairs. Group original and perturbation together; unique raw
trimmed source texts verified per side. Split each perturbation category by
SHA256("x283-mpb-v1:"+original text), 60% train floor, 20% validation floor,
remainder heldout; category with one pair goes to heldout. Equal class counts
by construction. No metadata, original pair counterpart, gold analysis,
category, or appended source prompt format supplied to classifier at runtime.
Original = label 0, missing = label 1; strip outer whitespace only. No text
exclusions or tuning after split. No claim of semantic near-duplicate
separation or absence of pretraining leakage.

Baseline: always answer, always hold, random 1/2. Cheap style-only supervised
logistic classifier on length, tokens, digits, numeric runs, unique numeric
runs, number of punctuation marks, uppercase chars, and non-ASCII chars.
StandardScaler plus LogisticRegression(C=1,max_iter=1000,random_state=42).
Candidate: union of word TF-IDF (1–2 grams, min_df=2, sublinear_tf=True)
and char TF-IDF (3–5 grams, min_df=2, sublinear_tf=True), same logistic
specification. Both fit on training pairs only. Each independently evaluates
fixed 0.5 threshold and validation-selected threshold from [.20,.25,...,.80].
Choose validation threshold minimizing (2*false answer on missing + false
hold on original), ties closest to 0.5 then lower threshold. Report scores
in heldout, category strata, pair both correct, wrong answers/releases
(missing classified original), wrong holds (original classified missing),
balanced accuracy, CPU/wall by fit and scoring, pickled bytes, and exact
thresholds. Cost excludes file loading and imports; record whole process
time separately when available. No power or paid compute.

Adoption gate: lexical calibrated vs style calibrated improves heldout
both-correct pairs by at least 10 percentage points, no greater false-answer
rate, at least 90% missing appropriately held and 80% originals allowed.
No claim of authority; even passing only supports further external tests,
since perturbations could carry stylistic signatures. Next compare actual
Dory and Inkling on a checksum-pinned subset of same heldout pairs, without
using counterparts at inference time.

Publish only source text hashes, split IDs, bounded predictions/scores and
metrics, not source texts. Independent audit reconstructs split from raw
pinned file, verifies one original+one perturbed per ID and disjoint groups,
independently recomputes all metrics, thresholds and gates, tests incorrect
label, altered split, missing prediction and duplicate ID controls. It does
not independently validate semantic correctness of source labels or neural
inference. Reproduction: python -m tools.x283_mpb_detector --source
/tmp/mpb-pinned/MPB.parquet --output /tmp/x283; then
python -m tools.x283_mpb_detector_audit --source /tmp/mpb-pinned/MPB.parquet
--output /tmp/x283.
