# X586 development: support-certified contrasts on a public designed experiment

Protocol [X586](../../docs/factorial-source-identifiability.md), preregistered in cf85a217c6f98474ef8a81b64bbf296c23440fc2; code and source frozen at 72a79ceb36a3f1d88815d6873f7a0ef40cf1abd7. Source: [NIST/SEMATECH Handbook §5.4.7.1](https://www.itl.nist.gov/div898/handbook/pri/section4/pri471.htm), modified ceramic experiment, 32 reported means of 15 repetitions and randomized run order. The standalone file link redirects, so [numeric table transcription](ceramic.csv) was pinned before execution (SHA-256 c03ab9523a15228801dcbc2b388a1ddae092b57ea4217daf89390e85c9aa9771). Independent parser confirmed all 32 distinct factor cells, full run-order permutation, published grand mean and five main-effect sums of squares. Table known at design time; no blind holdout, no raw repeat observations, no new physical interventions.

Evaluate 191 typed estimands across 95 authority masks (full, leave-one-out, every complementary half fraction). Exact support guard verifies receipt address, value, query, source digest, revision, and permissions with an independently constructed factor-space coefficient map prior to release. Baseline uses available positive and negative cells to estimate a contrast without enforcing complete support.

| Outcome | Guard | Available-cell baseline |
|---|---:|---:|
| Independently identified and exactly correct | 6,591 | 6,591 |
| HOLD | 11,554 | 5,822 |
| Unsupported releases | 0 | 5,732 |
| Incorrect numeric values | 0 | 5,732 |
| Incorrect sign | 0 | 1,797 |
| CPU seconds, first run | 0.812 | 0.332 |
| CPU seconds, repeat | 0.803 | 0.464 |

Every one of the 11,554 unsupported queries has a constructive witness: a 0.01 change to one unavailable support cell leaves visible evidence unchanged but changes the requested exact contrast. This is a proof of nonidentification of the exact *recorded-table functional* without extra assumptions, not proof that the sign always changes or that all statistical estimation is invalid. No inferred model closure, confidence interval, future causal effect or production recommendation. The baseline is not intended to be the strongest statistical estimator; it exposes a wrong-estimand failure. Guard cost 2.45× baseline CPU on first run, 1.73× on repeat; do not claim speedup. All six gates pass, including eight rejected mutations and deterministic repeats. Guard adopted as a narrow release contract, not as causal learning.

Main effects in reported response units: speed +10.573125, rate +20.908125, grit −39.786875, direction −198.473125, batch −64.859375. Reported-table grand mean 546.8959375. All agree with source anchors when squared and scaled as in its factorial ANOVA. Batch is context, not a controllable prescription.

Reproduce (stdlib only):
```sh
python -m tools.x586_factorial --source runs/X586-dev-001/ceramic.csv --out runs/X586-dev-001/receipts.json.gz
python -m tools.audit_x586 --source runs/X586-dev-001/ceramic.csv --input runs/X586-dev-001/receipts.json.gz --out runs/X586-dev-001/audit.json
python -m unittest discover -s tests -p test_x586_factorial.py -v
```

[Audit](audit.json), [compressed decision receipts](receipts.json.gz). Three targeted tests passed. Audit CPU 0.962s separate from each arm. Timing includes in-memory construction of candidate and publication checks, not real I/O or durable commit. No watts or paid compute measured. Next: source-linked natural-language request selection that distinguishes marginal, conditional and interaction estimands; independently confirm scope and reject unsupported or ambiguous intents before numeric publication. Use exact typed oracle and cheap parser before Dory/Inkling, freeze a new independently labeled question cohort.
