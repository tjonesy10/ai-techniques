# X578: actual Eos 0.8B CPU decision qualification

**Outcome:** The pinned released model runs locally on the CPU. It does
not qualify as an autonomous decision interface. Both-order correctness was
11/16 (25/32 views); one explicit HOLD view instead selected an action.
No weights, prompts, or thresholds were changed after seeing outcomes.

| Method | Both orders correct / 16 | Correct views / 32 | Unstable groups | False actions / 16 HOLD views |
|---|---:|---:|---:|---:|
| First candidate | 0 | 12 | 16 | 8 |
| Lexical overlap | 3 | 8 | 4 | 16 |
| Eos FP32 CPU | 11 | 25 | 4 | 1 |
| Exact supplied predicates | 16 | 32 | 0 | 0 |

The model beats cheap text heuristics on this small, explicit synthetic
qualification, but misses the frozen 14/16 threshold and zero-false-action
gate. Exact rules are both cheaper and safer where typed state is available.
The comparison does not establish broad semantic reasoning or external
generalization, or a production cost advantage.

## Inputs and implementation

[Model release](https://huggingface.co/vllm-sr/Decision-1.0-Eos-0.8B/tree/33e3c44f475b2e02a62ef1326e5168e74db3f411);
Apache-2.0 LICENSE and NOTICE reviewed. The NOTICE identifies Qwen3.5 0.8B
base revision 2fc06364715b967f1860aea9cf38778875588b17. The pinned artifacts
were downloaded by exact URL (not remote code discovery). All three LFS
SHA-256s matched Hub metadata: backbone 1,504,820,888 bytes, candidate
head 4,213,584 bytes, tokenizer 19,989,325 bytes. Exact expected digests
for these and the reviewed source/config files are in
[the harness](../../tools/x578_eos.py). Model metadata describes a
752,393,024-parameter text backbone and a 1,053,184-parameter FP32 head,
24 layers, of which six are full attention and 18 gated linear attention.
This is not a looped-depth model; it is a new distinct decision proposer
to compare with pretrained looped language models, not a replacement.

Reviewed the complete two executed modules (decision1_qwen and
decision1_system_one); local Python import, no trust_remote_code loader,
no networked service, no GPU kernels. The code builds segmented
prompt candidate endpoint positions and one final global query, scores
shared bilinear plus MLP head, and temperature-softmaxes at 1.0389139156246665.
The direct path calls the runtime with typed rows, so it does not exercise
the System One wrapper or all input-validation paths. It uses local
safetensors with strict expected shapes, dtypes and counts.

A source-document discrepancy: NOTICE's normalized maximum-probability
confidence formula is not the shipped choice_confidence implementation,
which uses the top-two probability margin (also a different Score
statistic). This run uses raw probability distributions only. Neither
concentration statistic is correctness or authorization.

The 5.17.0 Transformers loader warned about root decision1 model type
and a tokenizer regex pattern (suggested fix_mistral_regex=True), despite
the supplied tokenizer declaring Qwen2Tokenizer. CPU gated-delta and
convolution reference fallbacks were logged. We did not alter the
released path or tune around the warning; tokenizer parity against the
pinned raw tokenizer should be independently checked before future
competence claims. These warnings are not a causal explanation for errors.

## Reproduce

Preregistration and cohort committed remotely as
456090ca6c2de194b48eff1b47c1eca367de5fd2 before inference. The 32 views
represent 16 authored cases, four families; no outside assessment or
gold supplied to model. [Frozen protocol](../../docs/eos-cpu-qualification.md).
The flags are used only by the exact control, never QwenRuntime.
Fetch the nine named PIN files from the above model revision, with
the same directory layout, into a directory named eos. Use a separate
environment; install pinned CPU torch 2.10.0+cpu from the official
PyTorch CPU index, Transformers 5.17.0, safetensors 0.8.0 and
huggingface_hub 1.33.0. [Setup receipt](setup.json) has all installed
versions. This was a local isolated setup, not an environment-wide
dependency change. Invoke:

    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=6 MKL_NUM_THREADS=6 OPENBLAS_NUM_THREADS=1 python3 -m tools.x578_eos --root /path/to/eos --output /tmp/eos-results.json

The [cohort](cohort.json) hash is d9cc9c894cfb9e185304f4607eef430bba594e2a595e2880eb648ffaa2ae6efb.
The separate [audit](../../tools/audit_x578.py) enumerates fixed expected
case IDs and correct outcomes, checks full candidate-order identity,
finite normalized distribution and token count, and recomputes all
winners. Six controls (drop, duplicate, nonfinite, order swap, invalid
sum, bad token count) were rejected on actual results.
[Raw results](results.json), [audit receipt](audit.json).

## Resource boundary

32 rows, four batches of eight, 5,136 input tokens. Prediction
459.56 process CPU seconds / 83.63 wall seconds. Load 39.51 CPU /
15.08 wall seconds; child total 505.59 CPU / 105.44 wall seconds, peak
child RSS 4,843,836 KiB. Total CPU per both-order correct = 45.96 s
including load, import, digest check and inference. Separate setup:
weight/tokenizer curl and digest from 10:34:07 to 10:35:26 UTC,
~78.9 s wall; dependency install start 10:34:01 and exit 0 before
10:36:11, exact completion wall not instrumented. No joules or watts.

Control timings are descriptive in-process 100 repeats of all 32 rows
including audit, no concurrent model inference; the exact guard uses
explicit flags rather than text interpretation. These are not matched
general-purpose model tasks. The CPU path is a feasibility result,
not a service latency claim.

## Decision

Six integrity checks pass; competence fails. Do not deploy, calibrate on
this cohort, remove HOLD, or convert confidence to authority. Next compare
tokenizer parity before a genuinely new independently labeled typed
decision cohort (or a different model), with explicit missing correct
candidate and option-order controls. Keep exact runtime gates.

## Repository checks

All seven offline corpus/resource/preregistration/derived-findings/frontier/site/link
checks passed (4,785 ledger rows, 63 pinned resources).
`python3 -m unittest tests.test_x578_eos -v`: three targeted tests passed.
With the repository requirements installed separately from the model
environment, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m unittest
discover -s tests -v`: 709 tests, 708 passed and one skipped.
