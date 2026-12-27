# X345: Can a tiny extractive specialist make useful selective text answers?

The X344 interface test asks whether a passage supports an answer, but even a correct YES says nothing about which exact passage span answers the question. X118 and X170 found that retrieving or checking membership is not independent verification of meaning. Test a distinct, cheap proposal method before another large-model call.

## Data and freeze

Use official [SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/) train and dev JSON (CC BY-SA 4.0), exact SHA-256 in the executable. Filter paragraphs to 150–650 UTF-8 bytes with both answerable and impossible questions, question length 10–110 bytes. Answerable spans must match annotated source offsets; impossible rows must have no answer annotations. Salted deterministic choice of one question per type and distinct context per paragraph. Exclude all 88 X344 source paragraph hashes (both fit and held). Exclude dev article titles from train; partition train titles by hash into train and calibration. Select 256 train paragraphs (512 questions), 96 calibration paragraphs (192 questions), 128 dev paragraphs (256 questions). These three article sets are disjoint. No overlap of question IDs or context hashes; all 960 paired IDs frozen before fitting. Official annotations define task truth, not independent human adjudication. Balanced prevalence and source length deliberately limit external validity. Do not republish source passages, questions, or answers.

## Methods

Generate exactly the same candidate set for both arms: contiguous 1–8 lexical-token spans within punctuation-bounded sentence segments. Preserve character offsets and normalize answers by official SQuAD-style lowercase, punctuation/article removal, whitespace. Record candidate coverage ceiling independently of ranking. A fixed heuristic uses sentence/local overlap, distance to question terms, answer-type capitalization/digits, token repetition, length and stopword penalty. Learned ranker is a 23-feature (actual count recorded) class-balanced logistic regression (C=1, liblinear, deterministic seed), trained on all exact-normalized positives and up to 64 negatives per question (32 high lexical scores, 32 disjoint salted candidates) only from train. The question, passage and lexical features do not consult gold answers when generating candidates. Hard negatives include genuinely impossible questions. Model is a span proposer, not a language generator. Both arms rank distinct normalized spans and preserve top five original source offsets.

Operating point: independently for each arm, select highest correct accepted count, then fewer incorrect accepted, then higher score threshold on **calibration only**, requiring at least 12 accepted correct and empirical precision >=80%. If no threshold qualifies, HOLD all. No confidence guarantee or post-hoc threshold tuning. Holding an impossible question is a desirable abstention, but is not counted as a correct span answer. Report always-answer exact scores, top-five exact recall, candidate misses, held selective precision, useful correct spans, wrong supported and impossible releases, answerable holds, training CPU, shared candidate cost, method-specific CPU and parameter bytes. Include loading/fit separately; no neural calls.

Frozen gates for learned vs lexical: >=12 more always-answer exact answers on held, at least matched top-five recall, selective precision >=80%, >=32 correct released answers/128 answerable, <=6 impossible releases/128, combined candidate + ranking CPU <=3× lexical on held. Each gate reported separately; no selection from held. The full system cannot be considered successful unless all pass.

Audit published scored receipt against original source IDs, offsets, span digests, exact labels, top-five membership and development-only threshold selection; reject deliberate altered copied receipt. Audit regenerates candidate scores and rankings from the stored coefficient vector, without refitting. Repeat fitting independently for stronger reproducibility if adopted. A source span is evidence of presence, not proof that it answers the question. No general authorization, power or deployment claims.

```bash
PYTHONPATH=. python -m tools.x345_span_evidence --source /tmp/x345-source --output /tmp/x345 --prepare-only
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 python -m tools.x345_span_evidence --source /tmp/x345-source --output /tmp/x345
PYTHONPATH=. python -m tools.x345_span_evidence --source /tmp/x345-source --output /tmp/x345 --audit
```
