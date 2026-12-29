# X470: written recurrent attention, frozen versus refreshed context

[Frozen protocol](../../docs/wsp-kv-communication-protocol.md) · [Source review](../../docs/research-scans/2026-12-29-0630.md) · [Dory build review](../../docs/dory-runtime-review.md)

**Five of six gates pass; no CPU-economic adoption.** 60 fresh functional graphs across five sizes and three families, 1,080 complete traces, 21,096 terminal query predictions (includes both precisions and three modes), all exact. Independent binary exponentiation checks 17,280 query trajectory panels and 3,240 complete refreshed context-bank panels. All three deliberately corrupted receipts rejected; repeat byte-identical. This is a shared, analytically written dense attention/MLP on graph input vectors, not a pretrained language model or a learned weight edit. The original model run remains blocked; no new Dory inference.

| Mode | Attention calls after initial f | 128 nodes, one query, FP32 CPU s | 128 nodes, all starts, FP32 CPU s |
|---|---:|---:|---:|
| frozen | 31 | 0.06785 | 0.17219 |
| refresh | 5 | 0.03997 | 0.04401 |
| hybrid | 9 | 0.02404 | 0.04798 |

Each CPU aggregate is 12 instances; includes setup and forward/state readback. At 128 nodes, refreshed attention doubles effective pointer depth each call, and hybrid wins the sampled single-query FP32 stratum, while full refresh wins for all starts. This is not a lower-bound proof or practical LM cache guarantee. Ordinary exact pointer iteration/doubling is cheaper on every tested stratum under the frozen definition; many individual baseline timing readings were zero at the effective CPU-accounting granularity, so avoid dividing by zero or claiming a precise speedup. Full-bank trace readback raises measured neural cost.

Float16 halves persistent array bytes but is substantially slower on this CPU: 128-node all-start frozen/refresh/hybrid totals 21.465/3.526/6.211 CPU s. FP32 at 128 nodes stores 65,552 weight bytes (shared one-hot coordinate matrix and scalar FFN constants), 131,072 logical key/value bank bytes; the frozen one-query state is 512 bytes, refreshed full state 65,536 bytes. These are persistent arrays, not total live memory; input/cache/state can alias and temporary dense scores are excluded. Primary overall 74.947 CPU s; peak RSS 37,516 KiB. Independent audit 2.470 CPU s; repeat separate. No measured wall power.

Next: compress immutable address codes from one-hot width n to logarithmic binary addressing, account for softmax score buffers and test precision margins and collision controls across unseen sizes. This tests whether a more compact neural state improves the tradeoff without conflating fewer recurrent calls with less whole-system cost. Continue read-only runtime review; do not rebuild before source review and approval.

Reproduce:
```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x470_wsp_kv.py /tmp/x470
python3 tools/audit_x470_wsp_kv.py /tmp/x470
python3 tools/x470_wsp_kv.py /tmp/x470-repeat
cmp /tmp/x470/receipts.json.gz /tmp/x470-repeat/receipts.json.gz
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

[Score](score.json) · [Independent audit](audit.json) · [Receipts](receipts.json.gz)
