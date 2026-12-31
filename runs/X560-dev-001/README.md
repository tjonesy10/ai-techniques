# X560: recurrent chunk attention with a conservative exact-decision bound

**Result:** the routed approximation is cheaper in logical K/V row visits,
but it changes decisions. A conservative coordinate-error bound with
exact fallback preserves all tested decisions and eliminates the savings.
Retain exact attention on this CPU implementation.

[Protocol](../../docs/certified-loop-attention-protocol.md) and implementation
were frozen in remote main 942359d8250990b601137830c1bae799122c2c67
before the first fixture generation. The
[ROLM primary-source review](../../docs/research-scans/2026-12-31-0000.md)
motivates attention chunk summaries, not a claim that the published method
provides bitwise or decision-level equivalence. The fixture has 36
synthetic trajectories: three independent seeds, two lengths (512 and
4096), two layouts and three drift strengths, each with 16 sequential
queries. Four output coordinates are bounded in [0,1]. One head, no
trained checkpoint, actual recurrent model, text outcome, or GPU kernel.

| Arm | Correct argmax / 576 | Row visits | Fallbacks | CPU seconds / correct, forward / reverse |
|---|---:|---:|---:|---:|
| Exact | 576 | 1,327,104 | 0 | .00003917 / .00004276 |
| Frozen | 546 | 248,832 | 0 | .00001426 / .00001571 |
| Routed | 567 | 487,980 | 0 | .00020091 / .00018166 |
| Guarded | 576 | 1,444,908 | 406 | .00019825 / .00022200 |

Routed saves 63.2% logical row visits without fidelity; nine wrong
argmax outputs all occur in shuffled chunks under moderate or strong query
drift (93/96 and 90/96). Clustered routed decisions are all right in
this fixture, not an equivalence guarantee. Largest coordinate error
0.3674. The conservative bound is sound on every observed sample;
guarded resorts to exact attention in 406 of 468 non-refresh passes.
It increases row visits by 8.88% and costs 5.06x/5.19x CPU per correct
decision versus exact. Even low-drift guarded cases use 48/46 fallbacks
of 78 nonrefresh passes in clustered/shuffled layout respectively.
Both frozen economic gates fail. Row counts include two setup key
visits per distant row, not measured DRAM traffic; summary bytes
2,949,120 per routed arm are a separate estimate. NumPy single-thread
BLAS baseline is fast at these dimensions. Combined peak RSS 56,908 /
56,612 KiB; not per-arm RSS. Fixture CPU and subprocess wall in logs;
the independent audit is separate. No energy measurement.

Both order replays contain 4,608 output receipts total (36x16x4x2).
Independent elementwise score/weighted-sum evaluation confirms all exact
and guarded decisions, chunk outputs, routing, bounds, modeled visits
and summaries; all 4,608 mutated decisions rejected. All six integrity
gates pass. Audit had one JSON serialization error (NumPy int64 in
stratum visit count); converting this count to a built-in int only
allows report writing. No candidate, outcomes or thresholds changed;
original manifest and error log retained.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x560_loop_attention /tmp/a.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x560_loop_attention /tmp/b.json --reverse
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.audit_x560 /tmp/a.json /tmp/b.json /tmp/audit.json
python3 -m unittest discover -s tests -p test_x560_attention.py
```

Next: do not optimize the radius threshold on these scored fixtures.
A real, trace-qualified shared-cache checkpoint and compatible optimized
kernel are needed to establish whether ROLM's reported savings transfer.
If no such compute is available, use exact attention and direct
computation in the integrated persistent worker, and focus on acquiring
typed source inputs for dependent tasks. A 4-class head margin is not a
certificate of free-generation model reasoning or multi-layer correctness.

Final repository checks: 4,672 ledger records, 61 pinned resources,
preregistration, generated findings/frontier/site consistency, internal
Markdown links, and clean diff checks all passed. Full pinned-dependency
unit suite: 667 tests, 666 passed and one skipped.
