# X471: compact addressing and bounded score workspace

[Preregistered protocol](../../docs/wsp-compact-address-protocol.md) · [X470 baseline](../X470-heldout-001/README.md)

**The frozen primary failed.** It aborted on the strict signed-state assertion in the first 512-node graph, after the smaller graphs. At the failed coordinate the result was 0.9999998807907104 instead of exactly +1. Real-arithmetic separation was not sufficient to guarantee bit-exact floating-point writes: subtracting two rounded ReLU outputs can leave a residual even when the mathematical function is saturated. The original candidate code and thresholds are unchanged. This is not an accepted neural program at the large sizes.

A separate retrospective collector retained all 648 attempted strata, including failures, using the unchanged forward and strict readback. It independently checked 7,424 query and 1,296 bank panels from the **448 exact traces** (6,496 terminal predictions); 200 traces fail strict state readback. At n8 and n64 all 432 attempts succeeded, including FP16 and one-hot controls. At n512 and n1024 only 8 of 108 attempts per size succeeded; the other 100 per size fail. Full and tiled variants have identical failure counts. The collector and complete independent audit preserve every attempted configuration. Three corrupted panel digests were rejected. Repeated diagnostic receipts are byte-identical.

| n64 all-start refresh | Logical key/value bytes | Shared weight bytes | Max single score array |
|---|---:|---:|---:|
| FP32 one-hot tiled | 32,768 | 16,400 | 8,192 |
| FP32 signed full | 3,072 | 160 | 16,384 |
| FP32 signed tiled | 3,072 | 160 | 8,192 |
| FP16 signed tiled | 1,536 | 80 | 4,096 |

Signed code reduces bank bytes 90.625% at n64 where every trace passes. At 1024 code width 10 would imply a logical bank of 81,920 bytes rather than 8,388,608, but this is a projected layout and **not a successful execution result**. Neither lower storage nor tile size proves correctness. Under-dimension collisions were detected at preparation; deliberately bypassing uniqueness makes two different addresses yield the same nonbinary state, pre-snap absolute margin ~6.7e-9. Rejecting aliasing is necessary.

Diagnostic collector CPU 2.223 s includes reconstruction verification and failed work; peak process RSS 34,084 KiB; independent audit and repeat separate. Many timing measures are zero at the available CPU accounting granularity; no complete qualifying CPU speed comparison. Two of six frozen gates satisfied: n64 bank reduction and corruption/collision/repeat. Overall completeness, exact margin/state contract, large tiled acceptance and economic gates not satisfied. Do not promote. The direct code baseline remains preferred. No model inference, training, power measurement, or third-party code execution.

Next: replace cancellation-prone two-ReLU arithmetic with mathematically equivalent saturating clamp (one exact endpoint per sign) and test strict saturation on the failed fixture as a regression, then freeze a fresh disjoint cohort, larger sizes and tiled/full precision comparisons to establish transfer. Do not silently relax state equality or count this run as a success.

```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
# Original primary: expected strict-state AssertionError at 512 nodes
python tools/x471_compact_address.py /tmp/x471-original
# Unchanged candidate, retrospective coverage collector
python tools/diagnose_x471.py /tmp/x471
python tools/audit_x471_diagnostic.py /tmp/x471
python tools/diagnose_x471.py /tmp/x471-repeat
cmp /tmp/x471/diagnostic-receipts.json.gz /tmp/x471-repeat/diagnostic-receipts.json.gz
```

[Diagnostic score](diagnostic-score.json) · [Receipts including failures](diagnostic-receipts.json.gz) · [Independent integer audit](audit.json)
