# X492 held-out result: representation matters more than weight search

Frozen protocol: [X492](../../docs/wsp-representation-repair-protocol.md). Freeze commit is in `freeze`. One frozen run and independent receipt/adjacency recount. Google LLC PAWS-Wiki labeled_final, pinned Hugging Face revision 161ece9501cf0a11f3e48bd356eaa82de46d6a09. Attribution and exact source hashes in the protocol/implementation. No original text is committed.

| Readout | Correct / 8,000 | Equal token multisets (554) | Other pairs (7,446) |
|---|---:|---:|---:|
| Majority | 4,464 (55.80%) | 408 (73.65%) | 4,056 (54.47%) |
| Orderless ridge | 4,464 (55.80%) | 408 (73.65%) | 4,056 (54.47%) |
| Gated frozen-base residual | 4,528 (56.60%) | 472 (85.20%) | 4,056 (54.47%) |
| Full order-sensitive ridge | 6,361 (79.51%) | 468 (84.48%) | 5,893 (79.14%) |

Before the readout, a deterministic model restricted to unordered multisets for both sentences cannot distinguish 2,214 mixed-label groups covering 5,206 held-out rows. Even a clairvoyant lookup assigning majority label to each exact inventory pair must make at least 2,553 errors, capping this representation at 5,447/8,000 = 68.09% on these observed labels. A still coarser scalar feature map has at least 2,724 errors. This is an empirical impossibility bound on the frozen representation and labels, not a bound on other encoders or semantic truth. The full order encoder beat the exact-inventory bound by 914 correct answers, with no gradients (closed-form supervised ridge using training labels, validation-selected lambda). It is not a pretrained model or a Transformer. Group reuse is characteristic of PAWS word-swapping generation; this is intentionally adversarial, not natural language prevalence.

Gated patch preserved the frozen base weight digest and every actual score outside the 554 equal-multiset test rows; +64 correct in its target stratum (11.55 pp), +0.8 pp overall. Its measured per-correct CPU ratio was 1.12× the base. Joint model +1,897 correct (23.71 pp) overall and +1,837 outside gate, but all-order CPU per correct was ~2.35× base; no equal-budget superiority asserted. Base readout itself did not exceed majority. Compare against stronger neural or linguistic baselines in future before general adoption.

All six preregistered gates passed. 8,000 paired score/label receipts independently recounted; 16,000 recurrent adjacency accumulators matched direct zip counts; 8,000 swapped pairs had identical features. This supports keeping source representation and output architecture in the repair search, not adopting a broad neural replacement. The recurrent component is a small previous-token state transition, not a looped transformer. Exact computation with ordinary arrays remains the practical comparator.

CPU (feature map instrumentation): training + validation features 12.330 s; fit/validation selection 0.059 s; test base features 0.568 s; all-order features 1.335 s; selective additional features incl. tokenization 0.077 s. Readouts below 0.001 s; total process CPU (internal) 15.794 s, peak RSS 457,328 KiB. Shell timing 16.875 CPU s / 16.883 wall s; audit 4.159 CPU s / 4.160 wall s. Source file setup in worker 1.219 s wall; download unmeasured. No power or paid compute. CPU per correct excludes amortizable setup/fitting, reported separately.

To reproduce: fetch the three pinned parquet artifacts, verify the SHA256s in `tools/x492_representation.py`, then run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x492_representation.py /path/to/pinned/parquet /tmp/x492
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/audit_x492.py /path/to/pinned/parquet /tmp/x492
```

For audit-only replay, copy summary.json and decompress receipts.jsonl.gz to receipts.jsonl in a fresh output directory. Dependency environment CPython 3.12.16, NumPy 2.3.5, PyArrow 25.0.1. Initial timed launcher failed before Python started because /usr/bin/time was absent; bash time then succeeded (one complete held-out run).
