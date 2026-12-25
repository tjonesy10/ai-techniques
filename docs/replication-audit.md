# Adversarial replication audit

This page is a protocol. Verdicts and numbers belong in [`data/replications.jsonl`](../data/replications.jsonl) and the generated [findings scoreboard](findings.md). Do not copy old narrative counts forward.

## Selection

Audit the positive local results that current conclusions lean on most:

| Audit | Original | Why it matters |
|---|---|---|
| X83 | X18 CLINC150 held-out routing | Cited as a frozen public specialist result |
| X84 | X53 AG News cascade | Cited as a cascade that survived a public test |
| X85 | X61 WikiSQL typed slots | Held-out learned vs lexical gain |
| X86 | X67 amortized map memory | Held-out expansion reduction on a maze |
| X87 | X31 RuleTaker grounded solver | Held-out exact agreement with an independent SAT oracle |

## Attack plan

For each original result, try to break it:

1. Rerun from pinned artifacts where CPU-feasible.
2. Check leakage between development/calibration and held-out rows.
3. Check whether thresholds were chosen on held-out data.
4. Measure seed sensitivity when the method is stochastic.
5. Compare against a weak or cheaper baseline that the original conclusion might have underplayed.
6. Record `replicated`, `partially`, or `failed` with evidence. Do not massage numbers.

## Verdict rules

- **replicated**: primary integer counts match the original report, hashes of pinned inputs match, and the original qualitative conclusion still holds.
- **partially**: the qualitative conclusion holds, but counts, environment or secondary claims differ.
- **failed**: the original qualitative conclusion does not survive the rerun or a leakage/threshold attack.

A partial or failed verdict is a useful result.
