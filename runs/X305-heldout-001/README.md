# X305: typed, source-backed API argument checks — negative adoption

[Protocol](../../docs/api-bank-argument-support-protocol.md). This is an annotated-candidate admission diagnostic, not argument generation or actual API execution. Of 399 pinned source rows, exclude all 54 rows in the 12 X303 dialogue groups; 29 remaining annotations fail strict literal parsing and 27 fail nonempty exact primitive schema eligibility. 289 eligible rows across 174 groups; one per group, 37 donor development and 137 test. 637 candidates: 137 gold, 137 missing field, 137 wrong type, 137 same-type donor, 89 distinct same-type swaps.

| Policy | Gold accepted /137 | Missing /137 | Wrong type /137 | Donor /137 | Swaps /89 | Scoring CPU s |
|---|---:|---:|---:|---:|---:|---:|
| Schema only | 137 | 0 | 0 | 137 | 89 | .00103 |
| Full dialogue literal | 94 | 0 | 0 | 1 | 48 | .01733 |
| All marked user lines | 80 | 0 | 0 | 1 | 40 | .00544 |
| Current user line | 63 | 0 | 0 | 1 | 28 | .00262 |
| All user lines + nearby field cue | 38 | 0 | 0 | 0 | 1 | .00705 |

No policy passes all registered gates. Structural validation alone admits every well-typed swap and donor. Full literal checks retain 68.6% gold and reject 99.3% donor negatives, but admit 48/89 swaps. Anchoring values to nearby field-name tokens cuts accepted swaps to 1/89 and donor to zero, but retains only 27.7% of gold — not a viable general admission mechanism. All five policies pass CPU and missing/type checks, 3/5 gates each except anchored 4/5. Source setup .04713 CPU s, scoring per gold and exact strata in report.

Missing/type are deliberately malformed; donor/swap are annotation-disagreement diagnostics and not independently semantic-invalid in every possible setting. Literal absence may be valid due to paraphrase, date conversion, defaults or earlier trusted system state; literal presence is not role binding or authority. No model inference, raw calls or argument values published, no power. Independent regex evaluator checked 637 candidates / 3,185 decisions. Byte-identical repeat and corruption rejection. Use source-scoped field binding and independent acceptance instead of simply adding context or model agreement; matched semantic role assignment with a model on these same frozen cases is the next diagnostic, not a new independent heldout transfer.

[Report](report.json) · [Audit](audit.json) · [Receipts](rows.jsonl)
