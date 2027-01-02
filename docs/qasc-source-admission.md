# X671: QASC evidence-only source admission

The [QASC paper](https://arxiv.org/abs/1910.11473) and
[publisher repository](https://github.com/allenai/qasc) describe 9,980
eight-way science items with two human-selected compositional facts.
The test split has no answer key or annotated facts; never submit
predictions to its leaderboard. The dataset license is CC BY 4.0.
The authors intentionally group related seed facts across splits, but
we additionally require exact normalized question and individual-fact
disjointness. Oracle facts are selected with knowledge of the answer:
future tasks are evidence-conditioned reasoning, **not retrieval**.

Pin the [publisher HF dataset](https://huggingface.co/datasets/allenai/qasc)
revision a34ba204eb9a33b919c10cc08f4f1c8dae5ec070, using its LFS tree:

| split | rows | bytes | SHA-256 |
|---|---:|---:|---|
| train | 8134 | 1967904 | b9a297b5ab55f1605c7682ffbb7042c26d7ecb9ff1e1aa5a820d4e791c8302d1 |
| validation | 926 | 223553 | d1ae34ae13c5fce2c55305372c203c6cdb789728d0d7e5ea2956d55bc33f40ae |
| test | 920 | 158241 | 495cfbd17abc1720b54785cdce68825104aaf60d7b8bdb2acac62157a31eb517 |

Pre-freeze identity and sizes before downloading. Verify all three
files against those pins, and reuse the three X669/X670 SciQ byte pins.
Check arrow field types and counts; only read QASC id/question/choices
and fact1/fact2 for train/validation. Test only id/question (never facts
or label); answerKey, combinedfact and formatted_question excluded from
every analysis. Compare exact normalized QASC question or individual
fact against any prior SciQ question/support and test questions;
quarantine matching rows. Also quarantine both sides of any train/dev
question or individual-fact collision including swapped fact order.
Reject malformed fields, eight-choice failures, duplicate IDs, or
equal normalized choice strings; quarantine duplicate questions within
each split (all copies). Normalization NFKC, casefold, Unicode
alphanumeric token sequence. Report only counts and hashes for eligible
IDs; no raw rows, answers, scoring or new model calls.

Primary gate: three byte and row counts, unique IDs across splits,
expected schema, independently recounted cross-split intersections,
at least 24 validation rows and 100 train rows surviving. A failure
means source HOLD; no automatic schema fallback. Same-author independent
set recount, synthetic controls for swapped facts and invalid input.
120 wall seconds and 90 CPU seconds after acquisition; zero paid compute.
No model-pretraining disjointness claim or operational release. A later
separate preregistration must freeze proposer inputs before label access.
