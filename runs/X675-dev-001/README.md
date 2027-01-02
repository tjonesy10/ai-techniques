# X675: actual frozen QASC reserve transfer

**Gate failed at both depths.** All 384 actual forwards completed on
48 frozen source-component-disjoint reserve cases. No qualification
rows repeated. Preregistered implementation commit
`046f77846b0322f616ed1b35dbd60dc6bef7ff13`; raw predictions and
receipts frozen at `1466bc6470f6603b06a1a580d618cab709444aed`
before reading the 48 publisher answerKey values.

| Arm | Correct | Wrong | Hold |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 48 |
| Literal | 29 | 2 | 17 |
| One loop, question only | 7 | 3 | 38 |
| One loop, both facts | 16 | 2 | 30 |
| Two loops, question only | 11 | 2 | 35 |
| Two loops, both facts | 29 | 1 | 18 |

Both-facts two loops provide 13 more correct than one loop, one
fewer wrong, but fail the preregistered >=40 correct/zero wrong gate.
Paired facts gain 20 correct at two loops and lose two formerly
correct; one newly wrong proposal. At one loop gain 12 and lose three
with two newly wrong. Literal matches two-loop correct count, but
also fails zero-error acceptance. Both-order agreement is not a
reliable verifier. The qualification result X674 did not transfer
at its required accuracy/risk level.

Per-depth full process CPU including all evidence and no-evidence
forwards and fresh model loading: 1350.78 vs 1722.61 seconds (+27.5%);
wall 230.68 vs 294.64 s, cumulative peak-child RSS 3301388 KiB.
Including shared reconstruction CPU, per correct both-facts proposal
84.76 vs 59.58 s (29.7% reduction), but quality gate failed, so no
adoption. Shared model/runtime restore 177.10 wall/321.94 CPU s.
First setup launcher failed before execution (/usr/bin/time absent);
Python resource measurement succeeded on the same setup. Source
acquisition was separately checked against six byte pins but un-timed;
verification/link/preparation 8.15 wall s, no power inference.
No full-system efficiency guarantee.

Six focused regressions, separate count reconstruction, exact score
replay, seven repository checks. Same-author deterministic recount,
not independent reviewer. No operational release, no raw dataset text
published. Supplied facts are answer-conditioned; deletion is not a
causal proof. The 48 case panel is now closed to tuning. Next inspect
actual wrong/held proposals and paired literal outcomes only as
retrospective error analysis; a new source-disjoint cohort is required
for any new verifier or routing technique.
