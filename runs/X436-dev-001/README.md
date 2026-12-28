# X436 — cross-domain selective decision-model risk

**Three of six gates passed; no adoption.** Frozen remote `b5a8becde7d6d160b14f968cac4d8c9c539aeb3d`, [protocol](../../docs/decision-risk-domain-transfer.md). Independently replayed public recorded outputs from seven decision models on all 1,814 eligible RewardBench 2 items. The original study's random calibration/test split is not replicated: our six folds hold out an entire task subset per model, including all missing/refused/invalid output cases. No actual local model inference or new API call.

| Policy | Accepted / 12,698 | Wrong | Risk among accepted | Correct | calls/item | Folds passing ≤5% |
|---|---:|---:|---:|---:|---:|---:|
| Unrestricted valid first | 12,670 | 3,180 | 25.10% | 9,490 | 1.00 | 7/42 |
| One order, calibrated | 4,771 | 250 | 5.24% | 4,521 | 1.00 | 15/42 |
| Two unanimous, calibrated | 5,143 | 271 | 5.27% | 4,872 | 2.00 | 16/42 |
| Four unanimous, calibrated | 5,970 | 292 | 4.89% | 5,678 | 4.00 | 23/42 |
| Adaptive one/two order | 5,251 | 311 | 5.92% | 4,940 | 1.743 | 15/42 |

Aggregate risk is misleading. Four unanimous high-confidence responses yield pooled risk below 5%, but only 23/42 held-out model/domain folds achieve the target with nonzero accepts. Eight folds with ≥10 accepts exceed 10% wrong. OpenAI Decisions on Precise IF: 15/32 wrong (46.9%) even though four orderings agreed at the calibrated margin. Adaptive policy reaches 4940/5678 = 87.0% of the best fixed gate's correct accepted count (target 90%) and violates the 5% risk goal in too many domains; 20/40 wrong in one held-out Decisions Precise IF fold. Rune adaptive calibration found no adequate gate in all six folds. Some high accuracy on the Ties reference subset does not transfer to instruction following or math. A confidence gate selects a subset of predictions, not permission to act.

All 63,490 held-out decisions match a separately implemented predicate; 210 aggregate rows exactly match independent SQL counts; 11 negative controls pass; repeat byte-identical folds. Source digests match 23 pinned files, 50,691 valid orderings from 50,792 expected; 101 missing/invalid orderings held (including retries/invalid responses from separate attempt accounting). No conflicting successful requests recorded. Source code and manifests inspected, upstream scripts not executed. First run 21.83s wall / 21.82s CPU; repeat 20.64s wall / 20.61s CPU. Calls are nominal replay requests, not new inference time or current costs; model versions and paper comparator vary.

**Decision:** no blanket model- or ensemble-confidence gate for the persistent worker. Use decision models to order proposals for an independently checked task, not authorize publication. New domain requires its own calibration and observations; unknown domains hold. X435 current read/receipt predicate remains distinct from semantic answer correctness.

## Reproduce

```sh
git clone --branch pairwise-slots https://github.com/aix-sc/order-blind-decisions.git /tmp/order-decisions
git -C /tmp/order-decisions checkout c204bc98c2a0b2a6f5f01ed9d7434fe4cda82fa9
python3 -m tools.x436_decision_domain_risk /tmp/order-decisions /tmp/x436
```

Source: [author repository](https://github.com/aix-sc/order-blind-decisions/tree/c204bc98c2a0b2a6f5f01ed9d7434fe4cda82fa9), [paper](https://arxiv.org/abs/2612.34397v1). RewardBench 2: Allen Institute for AI and authors; ODC-By 1.0 database license, third-party response terms as stated in upstream notices. No raw prompts or model responses redistributed.

Verification: 399 passing full-suite tests; 3,702 validated records and 52 pinned resources; preregistration, derived outputs, links and diff all pass. Fold digest: `0bc9316d0bbc893c306e933567dbfa3fee6d6ca5e7d0b86c3756f2774c8c5a21`.
