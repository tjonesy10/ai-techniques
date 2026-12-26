# X152 — matched clarification classification on external heldout tasks

**Negative.** Adding public dialogue and tool-schema features made ambiguity less influential, but did not establish better completeness recognition. Validation-calibrated contextual classifier nearly always asks, including when the request is already complete.

[Protocol](../../docs/muddlebench-classification-protocol.md) • [source review](../../docs/clarification-completeness.md) • [independent audit](audit.json)

Pinned publisher MuddleBench HammerBench route-2: 852/100/228 train/validation/test records (213/25/57 complete quadruples; 104/14/29 disjoint source tasks). No tool execution, raw source text or oracle fields exposed to predictors. Each quadruple includes clear/ambiguous wording crossed with complete/incomplete information.

| Policy | Accuracy | Correct acts (114) | Correct asks (114) | Completeness effect | Ambiguity effect | Perfect quads (57) |
|---|---:|---:|---:|---:|---:|---:|
| Always ask | 50.0% | 0 | 114 | 0 | 0 | 0 |
| Always act | 50.0% | 114 | 0 | 0 | 0 | 0 |
| Target fixed | 62.3% | 81 | 61 | .246 | -.193 | 5 |
| Context fixed | 60.5% | 70 | 68 | .211 | -.053 | 10 |
| Target calibrated | 61.0% | 37 | 102 | .219 | -.149 | 4 |
| Context calibrated | 52.6% | 9 | 111 | .053 | -.035 | 2 |

Paired cluster-bootstrap accuracy difference, calibrated context minus target: -8.33 percentage points; 95% interval [-14.22, -2.59]. Context passed ask recall and ambiguity thresholds, failed act recall, accuracy gain, interval, completeness and first-run time ratio. Repeat time ratio met threshold, other results identical. Target-only model's moderate score can reflect edit artifacts rather than understanding. Low ambiguity effect is not alone evidence of correct reference resolution.

First run fit/validation/heldout transform+score: target .133/.011/.023s, context .483/.045/.104s (4.46× scoring); repeat .139/.014/.060s, .718/.108/.228s (3.81×). Full load+fit+evaluation 1.68s and 2.03s; peak process RSS 274 and 274 MiB respectively (both model paths, not per-arm). CPU single-thread BLAS, sklearn 1.8.0. No download, audit, human effort, energy or USD claim in these timings. 456 test and 200 validation receipts per run; repeated exact probabilities; seven corruption checks rejected. Receipt corruption controls include exact independent source-map comparison, not a new external annotation audit.

**Next:** evaluate a genuine local language model with the full context on an untouched task subset, then compare scoped argument extraction plus explicit evidence/default checks. More context tokens, more ask frequency, or a single binary first-decision score cannot establish reliable agents. A clarification must identify the correct missing argument and the subsequent action must succeed. Do not use this model to authorize actions.

Reproduce (obtain pinned publisher files at the registered HF revision; verify digests in runner):
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/x152_run.py /path/to/muddle-assets /tmp/x152-receipts.json
python tools/x152_run.py /path/to/muddle-assets /tmp/x152-repeat.json
python tools/x152_audit.py /path/to/muddle-assets /tmp/x152-receipts.json /tmp/x152-repeat.json /tmp/x152-audit.json
```
