# X350: Joint versus stagewise selective current/history routing

[Frozen protocol](../../docs/joint-context-routing-protocol.md). Replays X349's 1,344 measured reader branches on 672 paired questions. No new inference, model change or fresh heldout data. All 2,880 held policy decisions; each threshold fitted on the frozen domain-specific fit split, then checked on a disjoint source-group certificate split.

| Method | Scope | Correct | Wrong | Hold | Fallback | Precision | Modeled CPU s/correct |
|---|---|---:|---:|---:|---:|---:|---:|
| stagewise | candidate | 0 | 0 | 288 | 0.0% | n/a | n/a |
| stagewise | checked | 0 | 0 | 288 | 0.0% | n/a | n/a |
| joint | candidate | 0 | 0 | 288 | 0.0% | n/a | n/a |
| joint | checked | 0 | 0 | 288 | 0.0% | n/a | n/a |
| capped | candidate | 0 | 0 | 288 | 0.0% | n/a | n/a |
| capped | checked | 0 | 0 | 288 | 0.0% | n/a | n/a |
| current_native | candidate | 8 | 108 | 172 | 0.0% | 0.07 | 5.92 |
| history_native | candidate | 0 | 20 | 268 | 100.0% | 0.00 | n/a |
| current_local | candidate | 0 | 0 | 288 | 0.0% | n/a | n/a |
| history_local | candidate | 0 | 0 | 288 | 0.0% | n/a | n/a |

| Domain | Method | Wrong-free released cert groups | One-sided lower bound | Passed |
|---|---|---:|---:|---|
| cooking | stagewise | 0/0 | 0.000 | False |
| cooking | joint | 0/0 | 0.000 | False |
| cooking | capped | 0/0 | 0.000 | False |
| movies | stagewise | 0/0 | 0.000 | False |
| movies | joint | 0/0 | 0.000 | False |
| movies | capped | 0/0 | 0.000 | False |
| travel | stagewise | 0/0 | 0.000 | False |
| travel | joint | 0/0 | 0.000 | False |
| travel | capped | 0/0 | 0.000 | False |

Frozen gates 3/8: joint_correct_gain: fail, joint_wrong_nonincrease: pass, capped_budget: pass, capped_correct_retention: pass, capped_precision: fail, capped_cost: fail, checked_correct: fail, checked_precision: fail. Policy evaluation CPU 0.1135s. Branch costs are modeled from actual X349 per-case stage CPU, not an actual end-to-end routed service. Failures charged; no release means undefined precision and cost per correct. Certificate bounds concern released source groups with assumptions, not universal safety. No retraining, no energy claim.

Audit binds exact X349 receipt SHA, reconstructs 2,880 decisions and rejects a corrupted copy. [Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
