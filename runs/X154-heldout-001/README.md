# X154 — supervised tool and missing-slot localization

**Negative end-to-end gate; useful candidate retrieval finding.** Learning tool candidates improved its top-three recall from 187/228 to 226/228, but even a privileged correct tool does not make missing-argument localization reliable. Explicit output types expose an important distinction that binary ASK/ACT accuracy conceals.

Frozen [protocol](../../docs/muddlebench-slot-grounding-protocol.md), same pinned publisher-task-disjoint HammerBench as X152; 852 training, 100 validation, 228 test records (57 complete quads). Only train oracle labels supervise the models; all test candidate features from public request, context, candidate tool and required field schema. Test gold tool only selects a diagnostic after all candidates scored. No actual tool calls, generated question text or argument values; exact missing slot and tool scored.

| Policy | Tool top1 /228 | Tool top3 /228 | Binary asks /114 | Binary acts /114 | Exact ask+tool /114 | Exact act+tool /114 | Full exact /228 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Lexical ranking + calibrated slot | 104 | 187 | 92 | 35 | 23 | 11 | 34 |
| Learned ranking + calibrated slot | 162 | 226 | 104 | 26 | 41 | 13 | 54 |
| Privileged gold tool + calibrated slot | 228 | 228 | 105 | 25 | 50 | 25 | 75 |
| Learned ranking + fixed slot | 162 | 226 | 89 | 51 | 40 | 33 | 73 |

Calibrated threshold .30 all three arms, selected on validation only. Learned calibrated binary accuracy 57.0%, below X152 target calibrated 61.0% though above X152 context 52.6%; comparator target chosen by validation accuracy .58 vs .51. Paired source-task 95% CI on binary accuracy difference [-9.48, +1.42] pp. Completeness effect .140, ambiguity -.035. Only ask-recall gate passes. Correctly asking about any field isn't the same as identifying the needed field: 104 binary asks but 41 precise missing slot+tool. All required position-k fields present in public required-slot schema; no unsupported case excluded. The gold tool arm is privileged, not a fair operational baseline.

First fit/validation+calibration/scoring .776/.121/.253s, repeated .751/.136/.261s (single-thread BLAS sklearn 1.8.0). Process peak 279,652 / 279,668 KiB across all stages, not per policy. All predictions and candidate probabilities repeated exactly, independent 100 validation and 228 heldout record scoring per run, seven corrupted checks rejected. No raw request or hidden source values retained, only candidate schema identifiers, probabilities, predictions, and hashes. No power/cost conclusion.

**Implication:** use learned ranking as a shortlist only; 226/228 tool recall at top3 is promising in this split, not an authorization mechanism. Improve argument grounding with explicit evidence and independently verified value binding; keep separate coverage floors and correct tool/argument/action outcomes. Even privileged tool knowledge leaves 89/114 complete requests unnecessarily held at the calibrated threshold.

Reproduce with pinned source files:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x154_run SOURCE /tmp/x154-a.json
python -m tools.x154_run SOURCE /tmp/x154-b.json
python -m tools.x154_audit SOURCE /tmp/x154-a.json /tmp/x154-b.json /tmp/x154-audit.json
```
The published [compressed receipts](receipts.json.gz) and [repeat](repeat.json.gz) can be verified directly by the same auditor.
