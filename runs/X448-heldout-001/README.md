# X448: scoped confirmation of compact typed intent sets

**Six of seven frozen gates passed; calibrated candidate coverage failed.** A fixed top-two list is the best observed small list trade-off on this cohort; use the full list when missing the right intent is costly. This is a simulated source-label confirmation, not a human study or verified financial computation.

Using ConvFinQA's author-released archive, 160 public-dev rows from 160 reports with no report overlap with training or X447, plus normalized current-question repeat exclusion. One case per report, no label balancing. There were 159 supported: 53 select, 17 add, 62 divide, 26 subtract, one multiply; one unsupported OTHER. Fit 6,495 training turns; calibrate on 302 separate training reports. Current-only specialist top1 131/160, recent questions 104/160. Underlying annotation is the last operation, not a complete user intent specification. Repeated history hurts this classifier, not necessarily every context mechanism.

| Confirmation policy | Correct supported /159 | Missing supported | Wrong release | Mean choices incl. none | Questions |
|---|---:|---:|---:|---:|---:|
| Top1 |131|28|0|2.0000|160|
| Top2 |151|8|0|3.0000|160|
| Top3 |156|3|0|4.0000|160|
| Calibrated (nominal 90%) |137|22|0|2.0875|160|
| Full |159|0|0|7.0000|160|

All policies held the one unsupported case. Relative to full list, calibrated choices reduced by 70.18%, but 137/159 = 86.16% coverage fails nominal 90% and the <=5pp deficit against top3. Top2 yielded 94.97% supported with 57.14% fewer choices than full; top3 98.11% with 42.86% fewer. These are observed cohort results, not a general risk guarantee or calibrated top-two policy. One question per case in every policy; option count is not measured human attention or latency.

Every listed answer was independently sourced from the annotation simulator and bound to task digest, revision, exact option tuple and selection using a public fixture HMAC. Local SQLite records an idempotent release for supported confirmed choices. All 800 stale, 800 re-signed wrong scope, 800 wrong option tuple and 800 unsigned mutations denied; 800 repeated decisions matched, no duplicate rows. Controls also exercised held cases; do not call all of them authenticated valid releases. In a real system, authenticated confirmation can itself be wrong or manipulated, and label-based oracle approvals here deliberately do not test that. No external effect or user communication.

First complete run 8.352 elapsed / 8.349 parent CPU seconds, current fit 2.295 s, history 5.407 s, combined predictions .158 s, gate cost each includes five calls/control checks and in-memory SQLite; separate repeat 6.920 elapsed / 6.910 CPU. Peak first process RSS 379792 KiB. Exact non-timing receipt digest 999701ad8ac940d784734f6d71a3f6909fc070ba2c4780a139d6d143f4b12c45; repeat matched all rows. Input archive hash verified, independent annotation parser and SQL recount agree. Gates: source, audit, zero wrong, scoped replay, burden, repeat pass; coverage fails. No Dory/Inkling inference or energy measurements.

Next: test another source with actual ambiguity annotations, real clarification responses or multiple valid answer labels; compare fixed top-k vs calibrated list on prechosen supported coverage, allow explicit user correction, bind intent confirmation to actual W0 typed report source revision. This limited task supports independent confirmation before settlement, not source-grounded computation alone.

## Reproduce

[Protocol](../../docs/persistent-worker-intent-confirmation.md); [pinned archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6). Read data.zip without executing repository scripts. Source questions remain local. X447 receipts are used only to exclude reports.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x448_intent_confirmation /tmp/convfinqa/data.zip runs/X447-heldout-001/receipts.json /tmp/x448-result
python3 -m unittest discover -s tests -p 'test_x448*'
```

[Metrics](metrics.json), [receipts](receipts.json), [preregistration](preregistration.json).

Publication checks: generated findings/frontier/site, corpus 3,807 records, preregistration, 55 pinned HF resources, Markdown links and git diff check pass. Full suite 437 tests, 436 passed and one skipped. Three targeted tests pass.
