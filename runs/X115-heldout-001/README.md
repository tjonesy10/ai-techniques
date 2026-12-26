# X115: fixed-payload fast weights versus verbatim memory

**Registered gate failed.** Hybrid NLL 2.09734, selected512 2.09735 (gain +0.00001 nats; need >=.02), best equal-payload exact-memory NLL 1.41456 (hybrid gap +0.68278; need <=.02).

Independent CPU experiment inspired by [Hybrid CLS-v2](../../docs/hybrid-cls-v2-review.md), not a reproduction of its code or model. [Registered protocol](../../docs/bounded-fast-weight-memory-experiment.md), [registration](preregistration.json). Six disjoint-by-question public LongMemEval histories, each 3072 prefix + 128 subsequent continuation tokens. 127 scored positions per arm; no continuation or QA gold in training or selection. Same actual pinned 135M checkpoint, one-layer rank-one value-projection adapter (768 float32 scalars, 3072 B), 8 sequential AdamW steps per history. Original weights hash unchanged after each adapter. Pure frozen average surprisal over 64-token blocks chooses spans without looking at future tokens. No evidence archive/index, general QA, retrieval fallback, or whole-system constant-memory claim.

| Arm | Mean NLL ↓ | Payload B | Native cached prefix B | Histories better than zero /6 |
|---|---:|---:|---:|---:|
| zero | 2.119088 | 0 | 0 | 0 |
| full | 1.412973 | 6,144 | 141,557,760 | 6 |
| recent2048 | 1.414558 | 4,096 | 94,371,840 | 6 |
| selected2048 | 1.585884 | 4,096 | 94,371,840 | 6 |
| selected512 | 2.097348 | 1,024 | 23,592,960 | 4 |
| adapter | 2.119043 | 3,072 | 0 | 6 |
| hybrid | 2.097339 | 4,096 | 23,592,960 | 4 |

Adapter alone minus zero NLL: -0.000045; hybrid beats same spans on 5/6 histories; maximum post-step adapter delta norm 0.0297218. Lower NLL is not exact recall or successful task completion; six public histories may share distractor text or training overlap. No arbitrary question answerability is established.

## Measured component costs

| Arm | Selection s | Adapter fit s | Prefill s | Continuation s | Attributed cold total s |
|---|---:|---:|---:|---:|---:|
| zero | 0.000 | 0.000 | 0.000 | 1.086 | 12.559 |
| full | 0.000 | 0.000 | 83.624 | 2.737 | 97.834 |
| recent2048 | 0.000 | 0.000 | 37.045 | 1.974 | 50.492 |
| selected2048 | 20.845 | 0.000 | 36.266 | 2.056 | 70.641 |
| selected512 | 20.845 | 0.000 | 3.386 | 1.331 | 37.035 |
| adapter | 0.000 | 29.394 | 0.000 | 1.139 | 42.006 |
| hybrid | 20.845 | 29.394 | 3.763 | 1.437 | 66.912 |

All component times over six histories. Common data and integrity check 10.708s; model setup and base hash 0.765s; candidate full shell (all arms) 246.646s, peak process 3,117,180 KiB. Attributed cold sum uses actual shared stage measurements once per alternative, not an isolated per-arm process. Native cached prefix includes actual K/V tensors, excludes common model, allocator and subsequent continuation expansion; uint16 persistent token payload and FP32 adapter are different boundaries. Repeated continuation would reuse setup and prefill but was not measured; no claim about warm serving throughput, dollar cost or watts.

## Verification and reproduction

Independent receipt check reconstructs six histories, source hashes, selection and payload, 5334 finite per-token losses and all means, 48 step receipts, 288 salience scores; rejects six corruptions; 12.409s. This does not independently execute the candidate model. One fixed-history separate-process repeat: same source/selection/adapter hash True, max per-token NLL difference 0; 51.023s. [Aggregate summary](summary.json) preserves provenance and receipt hash, not raw text or adapted weights.

Pinned [X106 checkpoint assets](../X106-dev-001/assets.json), same [LongMemEval source](../X113-heldout-001/README.md), Python 3.12, Torch 2.8.0+cpu, Transformers 4.56.2. No licensed CLS-v2 code imported.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/bounded_fast_weight_memory.py SOURCE MODEL135 LOCAL_OUT
python tools/bounded_fast_weight_memory_audit.py SOURCE MODEL135 LOCAL_OUT
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 python tools/bounded_fast_weight_memory.py SOURCE MODEL135 REPEAT_OUT --limit 1
```

Next: separately measure sliced output-projection gradient/VRAM/RSS parity without changing the training objective; exact current-state retrieval and independently executed fallback remain necessary. A larger or differently placed adapter would be a new registered hypothesis, not a retune of X115.
