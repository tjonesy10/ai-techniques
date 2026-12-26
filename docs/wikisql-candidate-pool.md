# X279: affordable typed candidate retrieval before neural reranking

X278 found only 11/16 correct queries in its three blind candidates. A model
cannot recover an absent candidate. Test alternative inexpensive retrieval
on a larger sample with matched K budgets before more language-model calls.

Pinned WikiSQL parquet from X61, all three original SHA-256 pins verified.
Refit the existing X61 logistic column/condition rankers and linear
aggregation classifier using its fixed 9,000 eligible train and 1,500
validation rows and seed 61, no new post-test tuning. The model consumes
question/schema/grounded cells only. Use the official test split (already
examined by this lab, a new candidate-pool experiment not unseen dataset).
For each stratum zero condition/one grounded equality, select up to 300
unique table IDs, excluding already selected tables in the earlier stratum,
ranked by SHA-256 of "x279-candidate-census-v1:" + source index. Require
at least 200 per stratum else report incomplete. Confirm selected table
IDs disjoint from all source train/validation table IDs. Keep all sampled
rows, do not filter by baseline or candidate recall. No source question
content committed.

Rank all legal tuples (select, agg, condition) with SUM/AVG only on real
columns. Learned: rank candidate conditions by existing logistic decision
score, selected columns by logistic decision score for each candidate
condition, aggregation by existing SVC score. Sum ordinal ranks and
tie-break in order condition rank, selected rank, aggregation rank and
lexicographic tuple. Scores are ordinal, not calibrated joint probability.
Lexical: the exact X278 first three proposals, then add remaining tuples
by analogous lexical ranks, with existing lexical aggregation preference
first then fixed NONE, COUNT, MAX, MIN, SUM, AVG. Hybrid: interleave
learned and lexical lists starting with learned, skip duplicates.
Compare top 1, 3, 5 and 10 candidate recall on exactly the same rows;
at K=3 lexical is X278 baseline. Count available legal tuples; never make
duplicates. Top-1 exact is distinct from pool recall; none of these scores
establishes automatic semantic verification.

Primary gate: learned or hybrid top-3 recall >=80% AND >=10 percentage
points above lexical X278 top-3 recall across selected test sample.
Record separately whether top-1 improves over lexical, rank distribution,
coverage gaps, both strata, candidate scoring elapsed/CPU, model storage,
training/setup time, and resource per covered candidate. Matched-K
budgets do not prove matched downstream inference cost. No model calls,
no power inference; stage prerequisite for later Dory/Inkling reranking.
Stop after the single fixed fit and one census; 180s fit, 180s evaluation,
180s independent audit. No paid compute or retraining on test results.

Independent auditor reconstructs selected source indices/table disjointness,
validates all listed tuples, gold presence, rank list coverage and top-K
counts, and independently recomputes the X278 baseline plus learned and
hybrid ranking using frozen model parameters and independent enumeration.
Corrupt candidate identity, rank order, duplicate and omitted rows should
be rejected. Reproducibility: original source pins, per-row index and
candidate tuples, serialized-model SHA (local model only; no source text
or model vocabulary committed), fit receipt, aggregate metrics.
