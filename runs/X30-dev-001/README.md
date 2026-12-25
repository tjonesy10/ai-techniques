# X30 development run

The six-stage costing graph is a minimal example of work that can survive changes to the underlying world. The evaluator captures immutable stage receipts, dependency keys, fresh drafts, actual local release rows, and six subprocess exits.

| Cache | Recomputed post-change stages (of 66) | Wrong drafts | Obsolete old releases | Obsolete current releases | Crash recoveries |
|---|---:|---:|---:|---:|---:|
| Receipt only | 0 | 5 | 7 | 7 | 2/2 |
| Global revision | 60 | 0 | 0 | 0 | 2/2 |
| Scoped revision | 29 | 0 | 0 | 0 | 2/2 |

All 33 change outcomes and six crash outcomes agreed with the independent arithmetic and affected-set oracle. Four invalid controls rejected. Scoped keys saved 31 stage recomputations versus the deliberately conservative global cache (51.7% fewer); initial six stages per case excluded. A goal renewal or cancellation blocks stale release without invalidating pure artifacts. Equal-value correction and ABA still invalidate dependent provenance.

Both valid policies check immutable stage bindings and active goal epoch at local release; receipt-only is intentionally unsafe. The same final output value is not sufficient to prove current provenance. The two releases in a case use different synthetic request IDs. Exact same-ID retries replay historical effects, not new ones.

This is not a concurrency test, a model benchmark, a real project, an external API integration, or a watts measurement. No equal runtime/cost per stage assumption is justified. Next: verify declared dependencies against hidden reads, concurrent change/compute interleavings, and realistic task artifacts; explicitly separate pure reusable drafts from authorized effects.

Reproduce with:
```sh
python3 benchmarks/workflow_dag/evaluate.py --out /tmp/x30
python3 benchmarks/workflow_dag/verify.py --run /tmp/x30
python3 -m unittest discover -s tests -q
```
