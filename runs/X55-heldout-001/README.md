# X55: premise-aware specialist inference

Preregistered f322be8e74d5e3ff4f65dc641b1ac57041024a80 and froze model and code 1000aaa49d1cb06caef4c40d2c9aa6e03a51f459 before official test download. Primary source [Bowman et al.](https://arxiv.org/abs/1508.05326v1) reviewed through alphaXiv §§2–3, Tables 2, 3, 5. Train 24,000 from official training, dev 3,000 official validation, all 10,000 official test considered; exclude 176 unknown/no-consensus, 12 normalized premises in earlier selected fit/dev, zero duplicate pairs. Retain 9,812. Source parquet SHA 4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c. Label distribution 3363/3216/3233. Hypothesis-only is a diagnostic shortcut, deliberately cannot use evidence. Rich block is lexical interaction features, not a symbolic proof or replication of authors' POS-based model.

| Policy | Correct / 9812 | Accuracy | Rich calls | All-correct contrast groups / 36 | Median seconds |
|---|---:|---:|---:|---:|---:|
| hyp | 5929 | 60.43% | 0 | 0 | 0.065 |
| cheap | 5612 | 57.20% | 0 | 2 | 0.158 |
| rich | 6573 | 66.99% | 9812 | 14 | 0.704 |
| margin-25 | 6012 | 61.27% | 2453 | 7 | 0.358 |
| random-25 | 5842 | 59.54% | 2453 | 2 | 0.358 |
| margin-50 | 6352 | 64.74% | 4906 | 11 | 0.602 |
| random-50 | 6080 | 61.96% | 4906 | 4 | 0.547 |


**Registered cascade acceptance fails.** Rich improves cheap by 961 correct (9.79 percentage points); the cheap pair model actually loses to hypothesis-only by 317 (3.23 points), despite extra evidence. Margin routing at 25% uses 2,453 rich calls and achieves 6012/9812, 561 below rich (5.72 points), faster by 49.2%; at 50% 6352/9812, 221 below rich (2.25 points), elapsed lower by only 14.6%. Both margin policies beat matched random by 170/272 correct but neither gets within one point of rich. No unconditional cheap escalation recommendation. With a fixed budget the best choice depends on how much richer evidence improves the task and whether the cheaper model knows when it is wrong.

**Evidence-use diagnostic:** 36 groups (92 rows) share a normalized hypothesis but contain differing gold labels. A hypothesis-only classifier cannot distinguish members; 0/36 groups all correct. Cheap pairs manage 2/36; richer lexical interactions 14/36; 50% margin 11/36. This is an observed source subgroup, small and correlated, not a new independent benchmark. Rich is better but still fails most groups; overall label accuracy is not proof of genuine evidence-based reasoning. Group metric also depends on group size. Source annotations and shared-scene coreference can be ambiguous.

Independent verification of split, labels, dev score totals, selection, contrast groups and every aggregate: 3,000 dev, 9,812 test receipts, 68,684 policy decisions, six corruptions rejected. Actual partial scoring paths match full-model prediction arrays. Both archived receipts reproduced byte-for-byte and audit rerun. Setup fit measured hyp .477s/814,069B, cheap .963s/1,277,798B, rich 2.934s/6,501,277B. Portfolio requires both cheap and rich stored models; no disk loading, whole-system overhead, electricity or human-review measurement.

## Reproduce

Use public [pinned source](https://huggingface.co/datasets/stanfordnlp/snli/tree/cdb5c3d5eed6ead6e5a341c8e56e669bb666725b/plain_text), license CC-BY-SA-4.0. Fetch train, validation, test parquets under local names. Check hashes in frozen/report. Python 3.12.16, numpy 2.3.5, sklearn 1.8.0, pyarrow 25.0.1, one thread. Run `python3 benchmarks/snli_evidence/evaluate.py train SOURCE OUT`, then `... test SOURCE OUT`, then `python3 benchmarks/snli_evidence/verify.py SOURCE OUT`. Alternatively `python3 benchmarks/snli_evidence/restore_receipts.py runs/X55-heldout-001 OUT` and verify source and archived receipts without inference. No raw source text or model weights committed.

Next: build evidence-conditioned paired/counterfactual evaluation across another source and budget matched strong semantic models; separate classifier confidence from verification. Do not repeatedly tune on SNLI test.
