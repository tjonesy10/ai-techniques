# X464: Compile external English rulebooks into recurrent weights

[Protocol](../../docs/wsp-horn-proofwriter-protocol.md) · [Score](score.json) · [Independent audit](audit.json) · [Preregistration](preregistration.json).

The first external text-to-weight pilot in this focus track: [ProofWriter](https://aclanthology.org/2021.findings-acl.317/), externally authored synthetic English inference questions, not natural dialogue. Pinned public mirror depth-5 open-world unary attribute subset; 120 validation-disjoint randomly sampled test theories, 60 AttNeg and 60 AttNoneg, all 2,292 questions, no answer/depth selection. Grammar built on validation only (275 theories); relational/nontemplate language intentionally outside this cohort. Raw source text not redistributed.

| Method | All 2,292 | QDep >=3 (851) |
|---|---:|---:|
| Explicit facts only | 1,092 (47.6%) | 131 (15.4%) |
| One shared recurrent step | 1,332 (58.1%) | 131 (15.4%) |
| Two steps | 1,572 (68.6%) | 131 (15.4%) |
| Four steps | 2,052 (89.5%) | 611 (71.8%) |
| Adaptive fixed-point, float32 / float16 | 2,292 (100%) | 851 (100%) |
| Direct symbolic closure | 2,292 (100%) | 851 (100%) |

All 120 theories parsed. Compiled weights implement conjunction via a threshold ReLU and disjunction via saturating the sum to one, with a persistent signed-literal state. The same weight matrices repeat until the whole state stops changing; explicit negation is distinct from missing information. The reference and numerical traces agree at **every** iteration in both precisions, 723 adaptive loop passes (includes the final unchanged check; mean 6.025 per theory). All 240 independently scored fact or rule deletion traces match; 373 question conclusions change. These are synthetic interventions on benchmark rules, not additional labeled real-world causal examples.

The simpler symbolic solver still wins on CPU. For all 120 rulebooks: direct closure 0.0105 CPU s, float32 compile 0.00584 + closure 0.01325 (1.82x direct), float16 compile 0.00454 + closure 0.02944 (3.24x). Parsing shared 0.0200 s. 6,692 grounded signed atoms and 3,428 grounded rules across theories, 1,543,616 total float32 tensor bytes (771,808 float16). These are sums of separate per-theory artifacts, not peak device memory. Each closure answers its entire question group; no model inference, no advantage over conventional code shown.

Primary total 1.0724 CPU s including dataset read/grouping/hash 0.8665 s, peak RSS 182,380 KiB; independent audit 0.9360 CPU s. Independent token parser and sequential least fixed-point evaluator verified all answers, round state digests and interventions; two deliberate corruptions rejected; compressed receipts reproduced byte-for-byte. Six preregistered gates pass. No training, actual pretrained looped transformer or general natural-language understanding claim, no power measurement. Next: relational and hand-written text transfer or genuine learned proposal before compile, then adaptive depth/routing and efficient sparse execution.

Reproduce from repository root (requires NumPy/PyArrow; source files checksum-bound in protocol):

```sh
mkdir -p /tmp/pw
curl -fL https://huggingface.co/datasets/tasksource/proofwriter/resolve/ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd/data/validation-00000-of-00001-8f79b25dd5b0f2c3.parquet -o /tmp/pw/dev.parquet
curl -fL https://huggingface.co/datasets/tasksource/proofwriter/resolve/ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd/data/test-00000-of-00001-3e27b013c60e12d8.parquet -o /tmp/pw/test.parquet
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.x464_wsp_horn /tmp/pw /tmp/x464
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.audit_x464_wsp_horn /tmp/pw /tmp/x464
cmp /tmp/x464/receipts.json.gz runs/X464-heldout-001/receipts.json.gz
python3 -m unittest discover -s tests -p test_wsp_horn.py
```
