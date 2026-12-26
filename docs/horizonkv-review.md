# HorizonKV: disk-backed query-dependent virtual attention

Maintainer supplied [HorizonKV](https://github.com/ashhart/HKV), v0.2.0, MIT. Reviewed December 26, 2026 at [29b30469a6405ccbc18466fe9efe968bd89a033c](https://github.com/ashhart/HKV/tree/29b30469a6405ccbc18466fe9efe968bd89a033c). This is an independent developer's reported system, not a peer-reviewed or independently reproduced hardware result.

## Why it matters

Keep a bounded recent/selected KV working set on the accelerator; quantize older keys and values and write blocks plus small min/max indices to SSD. A query ranks blocks using coordinate-wise upper bounds and midpoint scores, retrieves selected blocks, and attends to their retained tokens. For MLA the system archives compressed latents instead of expanding every head. Persist the archive and session metadata for fast reopening. No mandatory weight training/calibration is claimed, although optional group allocation uses attention tomography.

These are three distinct mechanisms: quantization (bytes per retained token), tiered placement and query-dependent selection (working-set size), and persistent session reuse (avoid recomputing old states). [TurboQuant](conditional-memory-and-kv-compression.md) primarily addresses bytes per vector; [LMCache and KVCache-Factory](kv-cache-research-resources.md) focus on reuse/placement and comparable compression policies. Physically retained older KV is **not** equivalent to perfect recall or authoritative external facts.

## Source-reported hardware results

| Paired Qwen4-35B-A3B 4-bit, 1,048,576 tokens | Stock MLX | HorizonKV |
|---|---:|---:|
| Passkey probes | 8/8 | 8/8 |
| Full-attention GPU KV only | 25 GiB | 10 MiB |
| Peak GPU memory, including weights/state | 57.595 GiB | 30.97 GiB |
| Process RSS, prefill / after probes | 2.857 / 2.872 GiB | 29.864 / 34.318 GiB |
| NVMe archive | 0 | 10.703 GiB |
| Mean prefill | 554.3 tok/s | 639.4 tok/s |
| Decode | 36.4 tok/s | 62.0 tok/s |

On the author's M5 Max, the GPU KV ratio is 2,560x, whereas peak device allocation ratio is 1.86x. The hybrid also retains 61.55 MiB of linear-state memory. Session open is 17.0 ms; reported first token 556.1 ms, with one successful resumed probe. These have different boundaries. The source reports 91.02% top-1 agreement over 256 autoregressive steps at 64K and KL 0.04651 nats, so not bit-exact output equivalence.

In the author's other comparisons, DeepSeek-Coder-V2-Lite 128K expanded-MLA baseline peak allocation 51,947.9 MiB versus HKV 8,697.1 MiB, but the 32K decode rate is slower with HKV (28.2 vs 45.7 tok/s). An absorbed-latent in-RAM baseline is needed before attributing the entire reduction to SSD tiering. 64K recall is only 3/8 for both. Vendor CPU MLA test is single synthetic layer and not NVIDIA throughput evidence.

Sources: [stock receipt](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/reports/phase8_qwen4_35b_stock_1m_receipt.json), [HKV receipt](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/reports/phase8_qwen4_35b_1m_receipt.json), [Phase 9 receipt](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/reports/phase9_groundbreaking_receipt.json), [MLA receipt](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/reports/phase9_deepseek_mla_receipt.json).

## Independent static audit

[Audit tool](../tools/audit_horizonkv.py) reads the pinned source JSON without importing third-party code; [deterministic receipt](../resources/audits/horizonkv-receipt-audit.json) preserves inspected file hashes. All 8 pairs match position, lookup key and expected value. All 16 prediction snippets begin with the expected complete number. Ratios above are arithmetically verified; no model inference, GPU/SSD measurement or correctness parity beyond these saved snippets is independently established.

Important source-code limits:

- The [offload comparison code](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/scripts/44_eval_groundbreaking_proofs.py) uses one KV group in layer 15 and 64 query vectors from 16 planted prompts computed without the preceding document context. Earlier layers' caches are trimmed during extraction. FlexGen and ShadowKV figures are modeled whole-model byte counts and a local rank-32 SVD proxy, not instrumented upstream serving engines. HKV bytes extrapolate one group's box/block reads across 128 selected groups; the comparison excludes extra reads and does not measure total PCIe/SSD traffic. HKV 86.04% top-32 recall, 35.2% attention mass and 0.8637 cosine versus the pre-RoPE SVD proxy 94.09%, 36.06% and 0.89392. It is an explicit quality/traffic tradeoff, not dominance.
- A min-max upper bound on dot products does not certify that a fixed top-budget list contains the actual top keys. The script proves this with three exact integer blocks: the largest bound is 20 but that block's true maximum is 0; largest midpoint belongs to a block with true max 12; the omitted block has true max 14. All bounds are valid. Thus fixed dual-channel selection is heuristic even with exact arithmetic. The actual benchmark checks quantized keys and float32 sums; the production selector uses bfloat16 intermediate calculations, so numerical bounds for original floating keys are not established by its test.
- [Archive implementation](https://github.com/ashhart/HKV/blob/29b30469a6405ccbc18466fe9efe968bd89a033c/palimpsest/mlx_x0/l4_archive.py) scans all box chunks, retaining each chunk's top lists before merging. Thus disk bytes and scan work grow with archive length, and scratch host candidate storage grows with chunk count in that code. The measured working set is bounded over the reported range, not a proof of asymptotically constant total RAM. Its host_bytes method counts archive payload/tail, not process RSS or OS page cache. macOS F_NOCACHE is best effort; Linux POSIX_FADV_DONTNEED is a cache advisory rather than guaranteed O_DIRECT.
- Persistence must be tested for tokenizer/model revision, position, precision, prompt-prefix and tenant identity; no shared session authorization is inferred from fast open. Global aggregation and revised facts need full-reference and adversarial evaluations.

## Next experiment

1. Pure CPU replay at equal selected-token budget: full exact attention, fixed recent window, centroid rank, upper-bound rank, dual-channel rank, and certified branch-and-bound fallback. Quantize separately to isolate quantization versus selection. Include distractors constructed to loosen boxes, multi-token spans, diffuse attention, shifted queries and near ties. Compare exact top-k, omitted softmax mass, output deviation, inspected blocks/bytes, cold/warm disk reads, and actual peak RSS. If exact selection is required, stop only when the largest remaining conservative upper bound cannot exceed the current kth exact score; otherwise treat a bounded-budget result as uncertain. Report worst-case scan/retrieval cost.
2. Small pinned text model with a compatible runtime: compare native KV/quantized in-RAM versus genuine disk tiering, holding weights and precision fixed. Include multi-turn source-grounded decisions, changing retrieval needs, global synthesis and cold restart; end-to-end correctness and accepted outcomes per second matter more than needle recall. Dory/Inkling's custom cyclic runtime is not a documented supported adapter.
3. Evaluate composition with cache quantization and versioned symbolic memory only after separate ablations; do not attach unreviewed upstream code to user sessions or launch paid jobs. Preserve cache archive as derived state, not a durable source of truth. Defer power measurements.

On current CPU-only hardware, the selection audit is feasible; Apple Silicon-specific end-to-end measurements require a compatible machine. No weights or dependencies installed for this review.
