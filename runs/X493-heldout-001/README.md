# X493: deeper Dory representations did not earn their extra compute

[Pre-registered protocol](../../docs/wsp-dory-hidden-protocol.md), frozen at the remote commit recorded in `freeze`. A complete actual model extraction run: the same pinned Dory2.0 Q4_K_M checkpoint, six CPU threads, context 1024, final normalized 3072-D model embedding; only loop count changed. No model text generation, checkpoint edits, gradients or paid compute. A closed-form supervised ridge readout selected its regularization on validation data. Google LLC PAWS-Wiki labeled_final; 32/12/24 train/validation/test inventory-disjoint groups, two opposite-label distinct ordered examples per group. This targets difficult inventory collisions, not general PAWS prevalence. PAWS is public and potentially seen during base pretraining. X492 had already used the official test split, but its row predictions were not used to select X493. The frozen full-train X492 readout is a comparator, not an independently newly fitted model.

| Representation/readout | Individual correct /48 | Strict paired rank /24 | Both correct /24 | Ties /24 |
|---|---:|---:|---:|---:|
| Unordered inventory | 24 | 0 | 0 | 24 |
| Matched order features | 39 | 23 | 15 | 1 |
| Full-train X492 order features | 40 | 23 | 16 | 1 |
| Dory one loop | 41 | 22 | 17 | 0 |
| Dory two loops | 41 | 23 | 17 | 0 |

Dory hidden embeddings support useful supervised linear discrimination, despite prior output-label failures on different tasks. However, depth two scores one more pair rank and no more individual or both-correct groups than depth one. The full-train compact order baseline scores one fewer individual answer but the same strict rank. With this small targeted sample, do not infer broad model accuracy, a statistically definitive depth effect, or semantic understanding. Additional recurrence did not meet the preregistered improvement gates.

Both depths preserved 15/16 reversed predictions, 8/8 reversed pair-rank comparisons and 8/8 repeated predictions. Repeat raw float vectors matched exactly (max absolute 0). Independent SVD reconstruction of the trained primal readouts and source labels, group disjointness, Gram entries, and all 320 vector receipts passed; eight deliberately corrupted row identities or scores were rejected. All 160 prompts per depth completed inside the per-depth wall budget. Six gates: pass, fail, fail, pass, pass, fail. No adoption.

| Cost (CPU-only) | One loop | Two loops | Ordered comparator |
|---|---:|---:|---:|
| Primary test feature CPU | 592.677 s | 792.402 s | 0.007131 s |
| Primary test feature CPU / correct | 14.456 s | 19.327 s | 0.000178 s (full-train) |
| Entire extraction child CPU (all 160 rows + load) | 1928.630 s | 2756.318 s | — |
| Entire extraction child wall | 338.204 s | 479.210 s | — |
| Child peak RSS | 3,366,660 KiB | 3,391,764 KiB | — |

Two-loop per-correct feature costs 1.337x one loop, roughly 108,412x the full-train order comparator on this deliberately narrow workload. All 160 lexical feature rows cost 0.024477 s CPU; matched readout fit/selection 0.001779 s, one-loop 0.000742 s, two-loop 0.000701 s. Score process 4.642 CPU s including source setup, independent audit 2.869 CPU s. Source/model downloads and runtime rebuild were not timed. Costs are measured on this CPU host; no GPU or energy claim, and the full-train baseline's historical fit cost is not included in inference cost. Both model and baseline report inference feature CPU per correct separately from setup/fit. Model extraction was serial by prompt and not an optimized serving benchmark.

**Decision:** keep exact/simple ordered features for these cases. Test whether a cheap specialist can identify a meaningful held-for-review subset that actually benefits from frozen model features, using a new group-disjoint cohort and frozen held-out gate. Do not tune routing on these 48 targets or spend extra loops merely because embeddings differ. A learned readout supports representation access; it does not establish that a weight edit has transferred or that a model generates the correct label directly.

## Reproduce

Use the pinned source/tokenizer and build commands in [runtime review](../../docs/dory-runtime-review.md) and [probe preflight](../../docs/wsp-dory-hidden-probe-preflight.md). Compile `tools/x493_embedding_probe.cpp` as `/tmp/dory-isolated/embedding-probe` and put SHA-pinned GGUF at `/tmp/dory-isolated/dory.gguf`. Download the three pinned parquet files and verify hashes using the X492 source instructions. Run from repo root with single-threaded NumPy:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p /tmp/x493-replay /tmp/x493-replay-output
python3 tools/x493_prepare.py /path/to/pinned/parquet /tmp/x493-replay-output /tmp/x493-replay
python3 tools/x493_run.py 1 /tmp/x493-replay /tmp/x493-replay-output
python3 tools/x493_run.py 2 /tmp/x493-replay /tmp/x493-replay-output
python3 tools/x493_score.py /path/to/pinned/parquet /tmp/x493-replay-output /tmp/x493-replay
python3 tools/audit_x493.py /path/to/pinned/parquet /tmp/x493-replay-output /tmp/x493-replay
```

Original text and raw vectors are transient. `gram.npz` contains normalized Gram matrices for replay of fitted dual scores, not raw embeddings. `receipts.jsonl.gz` contains per-row source identifiers, labels, scores, vector digests, timing and lexical features. Independent raw-vector audit requires reconstructing raw vectors via the model probe, which was performed in the original run. Timing and exact float digests can change across hardware/builds. Source hashes, model SHA and runtime source pin are recorded. The original run used CPython 3.12.16, NumPy 2.3.5 and PyArrow 25.0.1.
