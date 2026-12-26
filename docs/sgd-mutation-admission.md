# X294: separate proposal correctness from mutation admission and review

X292 finds many correct span/slot proposals but no reliable confidence release
threshold. Rather than use its generation score as a permission decision,
learn an independent-purpose correctness/admission head from **out-of-fold
errors**. This is a predictive quality score, not an independent semantic
verifier or real authorization.

## Frozen source and split

Original SGD publisher pin e852981ae34990f4358979625854259302feaa78, CC BY-SA
4.0. Unchanged X292 train/cal files, splits, candidate models, labels and
factorized first-span proposal. Fresh test shards 010–012, disjoint from
X291–X293. Exact SHA256s in implementation. Known service/intent and
previous source-annotated state supplied, which assumes a correct prior
ledger. No gold spans, options or current state in prediction features.
Every X292-eligible case is included; unsupported one-mutation contract
cases require HOLD even if a complex dialogue legitimately changes state.

Refit unchanged X292 scorer pair on entire X292 train, require recorded
pickle SHA256. For training the admission heads only, split X292 train by
SHA256("x294-oof:"+dialogue ID) mod4. Train proposal scorer on other3 folds,
score each withheld fold; no dialogue overlap. Use all out-of-fold proposals
including errors; no test or calibration used for training. Then apply
frozen full-training proposer plus fixed gates to X292 calibration and
new test. No reuse of X292 test to tune thresholds. Do not publish source
values or model weights.

## Model and baselines

The candidate is fixed: X292 factorized field and span. All policies have
identical underlying proposals. Compare four scores: (1) X292 confidence
sum; (2) confidence sum with exact same-prior-value candidate held;
(3) logistic admission trained against supported-single-change labels;
(4) logistic correctness admission trained against exact proposal-match
labels. Both heads use FeatureHasher 2^16 and deterministic balanced
liblinear C=1/max_iter=200/seed0. Features: proposal span/slot score,
candidate margins, exact agreement with joint proposer, counts of
candidate fields/spans, preceding assistant and current user lexical
features and question/shape cues, prior slot presence, prior literal
match and match to any other field. No source labels or current state as
features. Candidate unavailable means HOLD for every policy. Gate
features are explicitly disjoint in purpose, not disjoint in data.
For each policy choose lowest calibration score with >=20 releases and
>=95% exact proposal precision, else all-HOLD. Thresholds stored before
test scoring. No post-test threshold selection.

Separate operating point: a budget to **inspect** floor(10% of all test
turns), not automatically commit. Rank candidate proposals by each score;
rank no-candidate rows last; deterministic SHA256 tie order; hash baseline
uses SHA256("x294-review:"+key) over all turns. Simulated perfect oracle
review accepts only exact source-annotation proposal (no human review or
new generation). Report correct accepted per review and supported recall.
Denominator includes unproductive reviews. Reviewer cannot repair a
wrong proposal or discover a missing one. This is not measured human labor.

Primary independent gates:
- Autonomous candidate release: correctness head >=95% observed precision,
  >=20 releases, >=25% recall of supported, >=5pp recall gain over the best
  calibrated other policy with precision at least .95; if none qualifies,
  compare all-HOLD recall 0. Precision undefined with no release.
- Triage: correctness head oracle-review precision >=10pp better than
  best other ranked policy (incl hash) at identical fixed 10% review
  budget. Report true, false and unproductive reviews, coverage, by service
  and seen/unseen service, raw proposal recall. If both gates fail, do not
  promote the admission scheme. Do not infer authority from either gate.

Resource accounting: four out-of-fold fits, held-fold scoring, full scorer
fit, gate fit, calibration and evaluation CPU/wall/RSS, local serialized
size, no power or paid compute. Report calibration/heldout counts and
logical review budget. Stop if source/model hash mismatch or 10 minutes
execution. Independent backward source join and score-to-decision
reconstruction, threshold and ranking verification, source/label/score
corruption controls; repeat deterministic receipts. No actual memory/API
writes or effects.
