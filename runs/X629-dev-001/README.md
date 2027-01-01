# X629 — assessment prediction commitment frozen

[Protocol](../../docs/order-log-assessment-freeze.md), implementation and four tests frozen at `621e5817d0d08d1dad352470166d6c300afed0ac` before source fetch. [Receipt](receipt.json). All six integrity gates passed. Exact source/census, all X626 cohort fields, X627 development prefix counts and digests, X628 selection and fit counts replayed. Assessment 1,999 cases, 12,734 completions, 10,735 adjacent opportunities; same-source independent prefix/gap recomputation and membership hash match.

| Fixed X628 arm | Fit keys | Prediction count | Top probability >=0.9 (not graded) | Median CPU s including digest |
|---|---:|---:|---:|---:|
| majority | 1 | 10,735 | 0 | 0.1640 |
| suffix1 | 8 | 10,735 | 5,477 | 0.1597 |
| suffix2 | 19 | 10,735 | 5,621 | 0.1678 |
| suffix3 | 32 | 10,735 | 5,621 | 0.1558 |

All four count-table and prediction SHA256 commitments in receipt, five rotated-order repeats exactly equal. Input digest `8b3bb73842bc3df0172476b77600268137eea7388cae5595fe1003468d57660c`. Fit CPU 0.463 s; entire run 11.851 CPU s, 50.248 wall s, 84,864 KiB peak RSS. Prediction timing includes observation iteration and digest; no CPU per correct until independent grading. Four synthetic regressions passed: final-target mutation, earlier-prefix invariance, cohort/duplicate rejection, no fit dependence on repair or assessment. No score, target pairing or raw row/prediction publication. Earlier structural census and source parsing necessarily read source labels, so this is a code-enforced prediction/grade boundary, not secrecy or an independent dataset. Retrospective only; not live visibility, terminal prediction, causal modeling or dispatch.

Next X630 evaluator-only, preregister and replay all four prediction hashes and fit-table/input hashes before pairing future target labels by case hash and ordinal. Independent label extraction and paired recount; report accuracy, NLL, high-confidence errors, costs and unchanged fixed-arm differences, no tuning or operational release.
