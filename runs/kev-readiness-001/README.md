# Kev-0.8B CPU readiness, 2026-12-25 UTC

Registered [smoke protocol](../../docs/kev-cpu-readiness.md) at `aaea4c043d8277b635d3cbaf00f4d4a1997f1359` before model inference.

**Pass:** publisher release archive 45,813,161 bytes, adapter/head and 1,746,942,600-byte base checkpoint independently verified against pinned hashes. Pinned source module Git blob checked. Python 3.12.16, Torch 2.8.0+cpu, Transformers 5.17.0, PEFT 0.21.0, Accelerate 1.15.0; additional wheel hashes in requirements. Loaded weights offline and safely deserialized head with weights_only=True. Local CPU four threads, FP32, LoRA merged, calibrated head temperature 2.3510958125672174.

Load 3.64 seconds; peak process RSS 5,106,420 KiB (~4.87 GiB). Two deliberately simple prompts returned normalized finite distributions, 0.392s and 0.371s; both preferred the obvious answer, not an accuracy benchmark. See [raw results](smoke.json). No HTTP service, paid calls, training, remote checkpoint code or energy measurements.

CPU fallback warning for reference PyTorch causal convolution and gated DeltaNet rules (optimized kernels not installed). This may materially affect latency; do not compare these smoke timings to unrelated GPU or generative model task timings.

Next: preregister controlled select-vs-verify paired tasks and order perturbations, compare same-model base readout when possible, a cheap deterministic gate and action verifier. BANKING77 appeared in training. Do not use these two readiness examples to estimate capability. Assets remain external, not committed; use the manifest and preparation script to restore after a computer reset.
