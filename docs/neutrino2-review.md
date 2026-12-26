# Neutrino-2: heavily compressed Inkling-2-Mini reasoner

Maintainer supplied [Fermion Research's December 23, 2026 release](https://www.fermionresearch.com/research/neutrino-2/). Reviewed December 26 against the pinned [model card](https://huggingface.co/FermionResearch/Neutrino-2/blob/527bb71910ee08d4332bbc1e531f2793fe6a7c8c/README.md), [weight manifest](https://huggingface.co/FermionResearch/Neutrino-2/blob/527bb71910ee08d4332bbc1e531f2793fe6a7c8c/WEIGHTS_MANIFEST.json), [draft card](https://huggingface.co/FermionResearch/Neutrino-2-Draft/blob/3fe722ca90d186221731f2a438c72f28e44756d3/README.md), [license](https://huggingface.co/FermionResearch/Neutrino-2/blob/527bb71910ee08d4332bbc1e531f2793fe6a7c8c/LICENSE.md) and [platform notes](https://www.fermionresearch.com/docs/platform-notes/). This is especially relevant because Inkling-2-Mini is already one of the lab's selected models. No weights, compiled runtime or third-party executable downloaded or installed for this review.

## Separate the mechanisms

1. Sub-2-bit packed checkpoint of the 26.4B looped Inkling model; authors claim to preserve the recurrent core. The server file is 4,795,427,584 bytes (about 1.4532 bits per nominal parameter including file overhead), not a 4.8B-parameter model. The actual compression recipe and per-tensor allocation were not disclosed in the reviewed material.
2. Hardware-specific fused kernels (Metal/ARM64/CUDA) consume compressed representations directly. A smaller checkpoint alone doesn't imply comparable throughput through a generic runtime.
3. A separately trained speculative head proposes multiple next tokens from target hidden representations. The vendor reports self-generated training data exceeding 165M tokens, and greedy parallel target verification. Draft-only overhead is approximately 137.54 MB (131 MiB) for Mac. Treat sampled output identity and target-logit equivalence as unverified. The draft card reports 50.3 tok/s without the head, while the launch and target card say 44.4; do not mix baselines. Current draft and platform pages also differ in NVIDIA single-session draft support. Pin runtime and head version.
4. Fermion-KV reduces dynamic context memory (separate from the weight format). Its algorithm/source and calibration details are not provided by the reviewed model card; compiled support is described. Do not assume it is TurboQuant, QJL, or HorizonKV.
5. The agent harness Collider (Apache-2.0) exposes workspace/tool/MCP integration, but model-side format requests are not grammar-guaranteed, and the public server does not expose logprobs per current platform docs. Keep exact verification outside the model. No real tools or external effects during experiments.

## Author-reported evidence and independent arithmetic audit

| Benchmark | Neutrino-2 | Official Inkling release | Delta pp |
|---|---:|---:|---:|
| MATH-500 | 98.40 | 98.40 | 0.00 |
| GSM8K | 96.36 | 96.44 | -0.08 |
| HumanEval+ | 93.29 | 92.68 | +0.61 |
| MGSM | 89.78 | 89.38 | +0.40 |
| IFEval strict | 89.65 | 92.98 | -3.33 |
| MMLU-Pro | 82.20 | 84.05 | -1.85 |
| GPQA-Diamond | 78.79 | 85.61 | -6.82 |
| BFCL single turn | 78.06 | 76.13 | +1.93 |
| MBPP+ | 76.19 | 76.46 | -0.27 |
| Equal benchmark mean | 86.97 | 88.01 | -1.05 (unrounded) |

The [independent card audit](../tools/audit_neutrino2_card.py) recomputes the macro aggregate and checks the total of 11,689 stated prompts; [saved receipt](../resources/audits/neutrino2-card-audit.json). The headline retention is a ratio of equal benchmark averages, 98.8121% using printed scores. An illustrative count-weighted calculation yields 85.1751 vs 85.1907%, but this is not a pooled pass rate because metrics have different scoring semantics and the input is rounded. The hardest science benchmark lost 6.82 pp, and instruction-following lost 3.33 pp; neither is captured well by the headline ratio. Authors used up to 30,000 thinking tokens, not necessarily the defaults. No per-sample paired outputs were obtained from the reviewed sources, so neither statistical significance nor zero-loop behavior was independently confirmed; the runtime advertises a loop breaker.

- **Weights:** server 4.80 GB; official comparison 19.53 GB, FP16 reference 52.14 GB. Mac main plus selected draft files total 4,979,460,352 bytes before tokenizer/runtime/scratch.
- **M5 Air single-stream:** reported 102.1 tok/s structured with head, 80.5 math with head, 44.4 plain GPU, 17.3 ARM CPU. Draft head steps aside above 32,768 context tokens per model card; don't infer 102 tok/s at 131K. These are not task completion rates. The 2,073 tok/s H100 figure is batched across 288 sessions at 78 GiB GPU allocation, not a single-session 2,073 tok/s.
- **131K context:** compact KV reportedly 0.85 GB versus FP16 4.48 GB; total unified memory 6.3 vs 9.9 GB. Balanced mode 1.01 GB/6.5 GB. Six planted probes passed; no broad multi-turn/changed-query proof. Authors also report 1.85x prefill and 1.35x decode at 65K, and 40 documents/4-model 16K KL evaluation without an independently reproduced result.

## License and reproducibility boundary

The checkpoint is a quantized derivative of Apache-2.0 Inkling-2-Mini. Fermion's specific community license 1.1 is **not** Apache-2.0: personal/research uses are permitted, eligible small organizations must register commercial use, and larger organizations generally require a commercial license outside a 30-day evaluation. Section 4 explicitly prohibits using the weights, outputs or activations to train, distill or improve a non-derivative language model. Keep Neutrino-2 output out of ordinary distillation, fine-tuning datasets and model-improvement traces; independent evaluation and reporting are explicitly permitted under the license. Runtime software may have separate terms. This is a reading of the publisher's terms, not a legal opinion.

Published file identities (not locally verified bytes):

- Server: 4,795,427,584 bytes; SHA-256 6829da9862772172c0b299a882e1529d4fbdf615f32700a428912c63bdeac7be
- Mac: 4,841,920,896 bytes; SHA-256 08112f22b4d24b6e71f2ea0b5f7dc01f086deab90045c36d524f78ea3a92e1e2
- Mac draft-v4: 137,539,456 bytes; SHA-256 3e9c7f4fd60bd39d76e811ddfdb32371c8b693ee0a0947aad8f2c3b00f40ac69 (card says runtime 0.3.23+; target manifest still references earlier variant)

Current platform notes explicitly say no CPU-only Linux support for Neutrino-2. The current x86-64 CPU-only cloud host has no NVIDIA device. The 17.3 tok/s CPU number is Apple ARM64, not this host or an Intel laptop. GPU support begins at 6GB with expert offload/16K context; 8GB for 32K and 16GB for 131K per current documentation. Intel integrated GPU is not listed in the supported path. Do not waste bandwidth downloading the checkpoint to an unsupported host. No paid hardware.

## Prioritized comparison

- **Gate A: runtime.** On an already authorized compatible Apple or NVIDIA machine, pin vendor wheel/binary, hashes, target and optional draft revision. Review package/license first; run only local synthetic evaluation, no exposed server, network tools or shell actions. Verify startup, tokenization, shape/context, finite outputs and stop handling. Keep our existing Inkling CPU baseline intact; don't treat the vendor numbers as comparably measured local outcomes.
- **Gate B: matched quality.** Compare original pinned Inkling (and equal-size quantized variants when compatible), Dory specialist and deterministic baseline on unseen text decision, verified code, uncertainty/abstention and source-grounded memory cases. Freeze prompts, ending rules, loop breaker, context, allowed loop count/effort and generator token cap; count timeouts and invalid outputs. Report quality per task class, not only average. No training with Neutrino-derived outputs.
- **Gate C: mechanism ablations.** Same target with/without draft, FP16/compact/balanced cache, cold/warm sessions, context sweep; sample greedy output identity and sampled distribution fidelity where tooling supports it, compare actual TTFT, total CPU/GPU time, RSS/device/disk, task completion/verification and retained accepted answers. No inference about watts from size/speed. Compare Fermion-KV with existing cache approaches only with matching quality and hardware boundaries.
- **Gate D: long work.** Use our versioned world state, deterministic action authority and independent validators. Test delayed facts, changed sources, corrections, ambiguous requests, and execution failures. Do not equate function-call syntax or needle recall with reliable long-term agent behavior.

This is a high-priority candidate for the same-parent compression experiment, not a validated substitute for Inkling in the lab. Continue compatible CPU research while hardware is unavailable.
