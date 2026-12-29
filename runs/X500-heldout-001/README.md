# X500: independent missing-interpretation review

**4/6 gates; no adoption.** A candidate catalog assembled by one annotator cannot be treated as exhaustive. Independent review reveals additional interpretations, but prioritizing apparently simple catalogs was worse for discovery than a hash-random allocation of the same review budget.

Source: original [AmbigNQ full archive](https://nlp.cs.washington.edu/ambigqa/data/ambignq.zip) (CC BY-SA 3.0; Min et al., [AmbigQA](https://arxiv.org/abs/2004.10645)), pinned SHA in [protocol](../../docs/ambignq-open-catalog-protocol.md); ClarifyingQA pinned CSV used only for disjointness check. All 1,215 dev groups with two or more annotations eligible, 787 single/nonunique excluded. None overlap prior ClarifyingQA IDs or normalized vague questions. 95 groups have third annotations. Two reciprocal views per group (2,430 total); they are paired, not independent. No raw source text or answer labels distributed. A second annotator is a source, not a newly elicited response or autonomous discovery mechanism.

| Policy | Reviews | Additional outcomes retained / 1,139 | Original NQ match / 2,430 | Third outcomes / 198 | Options incl. none |
|---|---:|---:|---:|---:|---:|
| Initial only | 0 | 0 | 1,652 | 197 | 6,597 |
| Always review, exact alias set | 2,430 | 1,139 | 1,828 | 198 | 8,890 |
| Hash half | 1,215 | 600 | 1,742 | 197 | 7,774 |
| Singleton first half | 1,215 | 325 | 1,734 | 198 | 7,392 |
| Multi first half | 1,215 | 834 | 1,741 | 197 | 8,105 |
| Always review, question-only dedup | 2,430 | 973 | 1,741 | 197 | 9,344 |

Novel outcome = another annotator's exact alias set has no normalized alias in common with any initial answer. The always-review alias union recovers all such observed outcomes by construction; this does not establish factual truth or all possible meanings. Original NQ matches improve 68.0%→75.2%; single-first improves 3.37 points but retains only 28.5% of novelty vs 52.7% hash and 73.2% multi-first; option burden 83.2% vs full, failing the 80% threshold. Naive same-question collapse loses 166 independently observed novel outcomes and adds display options by failing to combine different question wording with equal answer sets. Distinct candidate meaning is not identical to alias equivalence. Third-annotation baseline is near ceiling and has only 95 groups. No release based on any arm.

Source parse 0.866 CPU seconds, policy/evidence receipt generation 1.228 CPU seconds, peak RSS 89,880 KiB. This excludes effort by original annotators, not a cost of actual human review. Independent source and policy recount verified 14,580 receipts and rejected 43,740 rehashed corruption controls. Exact repeat receipts and non-timing results. Gates 1,2,3,5 pass, 4,6 fail. Power unmeasured.

Reproduce in a clean checkout:
```sh
curl -fL https://nlp.cs.washington.edu/ambigqa/data/ambignq.zip -o /tmp/ambignq.zip
curl -fL https://raw.githubusercontent.com/krasheninnikov/clarifyingqa/ac40666a8ba8616211589ebd2c29559a46b6d419/data/clarifyingqa.csv -o /tmp/clarifyingqa.csv
python3 tools/x500_open_catalog.py /tmp/ambignq.zip /tmp/clarifyingqa.csv
python3 tools/audit_x500.py /tmp/ambignq.zip /tmp/clarifyingqa.csv
```

The right next step is not another confidence threshold sweep. Discovery and selection are separate tasks. Compare actual task-model suitability on independent recorded decisions (SWE-Decision) and separately test operational session scheduling (Arbor). Neither a learned decision probability nor a cached state grants authorization or proves task success.
