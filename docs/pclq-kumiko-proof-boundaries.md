# PCLQ and Kumiko: verified primitives are not verified inference

2027-01-01. Source-based review for [inference RAM](inference-ram-frontier.md) and the [verified runtime](verified-compound-ai-spec.md). Maintainer leads: [PCLQ research](https://github.com/Altena-Works/research/tree/main/pclq), [quantized Muse-Glimmer](https://huggingface.co/4ltena/Muse-Glimmer-1.5-30B-PCLQ), [Kumiko runtime](https://github.com/Altena-Works/kumiko-runtime).

## Mechanism and evidence

Read the [English v1 paper](https://github.com/Altena-Works/research/blob/2f938cf294f470ac41b2e08fd93e19f80a099e4b/pclq/preprint/PCLQ_Polar_Coded_Lattice_Quantization_en.md), result JSON, both Lean files, and runtime README. Polar-coded lattice quantization uses a two-level polar coset lattice with 16,384-weight blocks, parity-split dual-ended fixed-length packet coding, rate-dependent canonical-prefix coding with a 4 KiB fast LUT, and GPU successive-cancellation list encoding. The absence of ANS and multiplications in the prefix decoder is not absence of multiplications in model inference.

Independently recounted the publisher's [24 configurations](https://github.com/Altena-Works/research/blob/2f938cf294f470ac41b2e08fd93e19f80a099e4b/pclq/results/certify_dualps_n16k_3seed.json): eight bitrates, three list sizes; all 24 report zero packet overflows and zero roundtrip error. At list size 64, recorded Gaussian rate-distortion gap to the Shannon bound is 0.1189–0.1652 dB, including 0.1392 at 4 bpw. These are Gaussian test weights, not general language-model correctness. GPU benchmark extrapolates 30B-equivalent encode time from 2.29M weights per configuration; paper itself distinguishes those extrapolations from actual complete-model downstream evaluation.

The later model card reports full 52-layer PTQ at actual 4.00514 bits/weight, 25,163,726,848 decoder parameters; arithmetic independently gives 11.733 GiB (=12.598 GB decimal), rather than 11.733 decimal GB as labeled. Embedding and head need original base checkpoint, not bundled decoder alone. Model card reports 0.614 hours PTQ, forward KL 0.017491, 96.01% top-1 token agreement on 49,056 target tokens across 96 sequences. This is promising token-distribution evidence but no independent downstream correctness study. At review, 4-bit is available; 2-bit in progress and 1.5/3/8-bit listed planned. Do not infer these checkpoints exist.

Runtime [pinned v4 README](https://github.com/Altena-Works/kumiko-runtime/tree/4069692aee320c4e007b87b5269e4024f279851b) reports RTX 5070 Ti 16GB with FP8 paged KV and Q4 head: allocated/reserved 14.19/14.41 GB (source labels), 16.11 tok/s at context 128, 15.17 at 12,288; 61.40 tok/s on a 192-token code-refactor speculative run (not generic decoding). v4 single-token throughput about 3.18× relative to own v3, not compared to a matched mature runtime. Default KV is O(T); optional Noesis-Halo bounded-memory scheme is distinct from weight quantization. Rust code is an AVX-512 VNNI CPU GEMV benchmark companion, not evidence the entire CUDA/Python runtime is pure Rust.

## Proof boundary audit

Read [seven paper invariants](https://github.com/Altena-Works/research/blob/2f938cf294f470ac41b2e08fd93e19f80a099e4b/pclq/lean/DualPsZeroAnsInvariants.lean) and [18 headline runtime axioms prints](https://github.com/Altena-Works/kumiko-runtime/blob/4069692aee320c4e007b87b5269e4024f279851b/formal/PclqRtInvariants.lean). Author reports Lean 4.36.0 passes; no Lean toolchain invoked here. Inspecting statements matters:

- Codec invariants cover involution, disjoint packet regions under length assumptions, prefix-LUT rules, positive RLE progress, buffer capacity and integer conversion. Not a proof that arbitrary damaged files are decoded safely by released C++/CUDA.
- Halo working-desk theorem proves conditional slot bounds/disjointness; it does not prove all process storage stays constant or that old knowledge remains retrievable.
- Double-buffer theorem proves alternating index slots differ; it does not prove asynchronous GPU races cannot occur without temporal synchronization assumptions and implementation refinement.
- Multiplicity theorem is exact integer repeated-addition algebra; numerical softmax, approximate key clustering and finite precision are separate.
- Speculative-chain theorem proves emitting matched drafts plus one token advances by 1..K+1; it does not prove greedy argmax equivalence or complete kernel correctness.
- Archive parity means decoding already quantized weights, not exact reproduction of original BF16 weights.

## Follow-up test

Audit pinned artifacts and source-to-spec refinement first; isolate safe checked packet decoder and malformed framing tests (length, truncation, overflow, invalid code, duplicate/corrupt metadata). Independently compare codec arithmetic to simple reference; replay held-out malformed frames, check model/backend exactness separately. If CPU AVX-512 supported and code audited, compare Rust companion and scalar baseline with end-to-end peak memory and cold-cache latency; qualify actual GPU weights only with sufficient authorized resources. Compare PCLQ against matched GGUF/Q4 and stronger lattice/trellis baselines, same model, datatype, context, batch, tasks, and inference budget. Run downstream correctness and retention before making any compression adoption claim. For Halo, use fresh long-context and contradiction tests and account for host/caches plus opaque storage; do not treat an index bound as perfect memory. No external code executed, weights downloaded, paid jobs or power measurements in this review.
