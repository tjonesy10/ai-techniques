# X587 development: verify the estimand, not only the number

[Protocol](../../docs/factorial-intent-binding.md) preregistration 4ed1df33ab852b0ba83ff3032c038936386999d1; authored fixture, candidate and independent factor-space recount frozen at ee9b6233f91dc2dc3ec2bee873bdd69881732dfc. [X586 source](../X586-dev-001/ceramic.csv), SHA-256 c03ab9523a15228801dcbc2b388a1ddae092b57ea4217daf89390e85c9aa9771. 60 distinct authored questions (12 in each of five categories); [question fixture](questions.tsv) SHA-256 db5e351559af8f933e6f918fe5e6f7258ae90efc4caf9ca1a14605f263ec618c. Original table plus one explicitly synthetic constant-response revision, six authority masks each. This is a development cohort, not independent human labels, blind external data, or evidence that the parser understands unrestricted language. Gold typed intent is supplied by the fixture in the confirmation arm, not inferred by the parser.

All proposals pass the existing source-support verifier before release. Three arms compare keyword global contrasts, conservative explicit syntax, and explicit typed selection with request/source/revision/permission binding. Audit calculates support and exact rational result independently from the bit-mask proposer and checks identity and source addresses for every released receipt. The confirmation comparison isolates the contribution of exact scope evidence, not language understanding.

| Per replay (720 request-state combinations per arm) | Axis keywords | Explicit grammar | Confirmed typed selection |
|---|---:|---:|---:|
| Correct identified settlements | 34 | 122 | 164 |
| Identified reference | 164 | 164 | 164 |
| Wrong-intent releases | 82 | 0 | 0 |
| Unsupported releases (subset of wrong releases) | 44 | 0 | 0 |
| Equal-number wrong-identity releases | 19 | 0 | 0 |
| HOLD | 604 | 598 | 556 |
| Exact proposal on distinct determinate questions (of 36) | 17 | 27 | 27 |
| Fixture confirmation records | 0 | 0 | 432 |
| CPU seconds, first replay | 0.04632 | 0.01664 | 0.02744 |
| CPU seconds, reversed order replay | 0.05026 | 0.02049 | 0.03726 |

The keyword approach returns correct arithmetic for the wrong question, even when the scalar equals the intended value. All eight substitutions denied: axes, context, reversed orientation, wrong request, source digest, revision, revoked permission and missing confirmation. All six gates passed, 2,160 decision receipts per replay and exact deterministic receipt repeat. Of the 60 questions, 36 have explicit fixture-confirmable typed intents; 432 represents 36 × 12 source/permission states requiring fresh fixture bindings, not 432 actual interactions with a person. Nine determinate questions fall outside the grammar; the fixture supplies their intended scope. No measured human review time, real authorization, cryptographic trust boundary, model improvement, or general causal claim. Do not infer overall efficiency from the millisecond synthetic timings: confirmation knowledge was supplied without measuring its acquisition. The controlled grammar is a useful advisory parser, not a permission to act. Explicit scope and exact verification are separate trusted interfaces.

Reproduce with only stdlib:
```sh
python -m tools.x587_intent --questions runs/X587-dev-001/questions.tsv --source runs/X586-dev-001/ceramic.csv --out runs/X587-dev-001/receipts.json.gz
python -m tools.audit_x587 --questions runs/X587-dev-001/questions.tsv --source runs/X586-dev-001/ceramic.csv --input runs/X587-dev-001/receipts.json.gz --out runs/X587-dev-001/audit.json
python -m unittest discover -s tests -p test_x587_intent.py -v
```

[Raw receipts](receipts.json.gz), [audit](audit.json). Three targeted tests passed. Audit CPU 0.1774s. No new model runs, paid compute or power measurement. Next: qualify a fresh publicly authored text-to-estimand cohort with independent exact query labels (not just answers); retain controlled grammar and complete typed menu as baselines. If no source meets admission/rights/exposure gates, stop scoring and record that obstacle rather than simulate more intent evidence.
