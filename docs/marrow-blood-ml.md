# Marrow: Blood as an ML execution backend

Review date: 2027-01-02 UTC. Upstream: [codepawl/marrow, v0.3.10](https://github.com/codepawl/marrow/tree/v0.3.10), MIT. Source and receipt review only; no compiler, model, or GPU execution. Do not interpret this as a replicated benchmark.

## Why it matters

Marrow is a concrete implementation of the native ML library opportunity, not merely a proposal to rewrite PyTorch. The package layout separates tensors, differentiation, neural-network layers, optimization, serialization and execution backends. The core manifest declares no capabilities; native GPU/BLAS/OS adapters have distinct trust boundaries. [Workspace](https://github.com/codepawl/marrow/blob/v0.3.10/workspace.blood), [core manifest](https://github.com/codepawl/marrow/blob/v0.3.10/pkg/marrow_core/package.blood), [transformer source](https://github.com/codepawl/marrow/blob/v0.3.10/pkg/marrow_nn/nn_transformer.blood).

Migration is feasible for a subset of PyTorch graphs, using exported PT2 or native Blood modules, and shared tensors can be registered once. The dedicated GPU stacks have separate implementations; a normal causal stack initializes independent layers. Do not conflate this with recurrent-depth execution or presume Dory/Inkling support. [Migration guide](https://github.com/codepawl/marrow/blob/v0.3.10/docs/pytorch-migration.md), [architectures](https://github.com/codepawl/marrow/blob/v0.3.10/docs/architectures.md).

The inspected KV implementation validates shape compatibility, handles cleanup on failed V append, and distinguishes dropping handles from releasing a live cache. These are useful invariants for independent checking; source checks and tests do not prove absence of bugs. The security policy explicitly includes native shims, parsers, server and capability violations. [Verification](https://github.com/codepawl/marrow/blob/v0.3.10/docs/verification.md), [security](https://github.com/codepawl/marrow/blob/v0.3.10/SECURITY.md).

## Recomputed publisher benchmark comparison

[Receipt](https://github.com/codepawl/marrow/blob/v0.3.10/results/t4-prefill-900mhz.json), Git blob 352cdaad5df1ad6456630ea3d7082dd284e28974. Qwen3-0.6B, one T4, FP16, batch 1, 16 generated tokens, 3 warmups / 8 measured passes per length, resident weights. Ratios below are competitor total median / marrow total median; not independent measurements.

| Prompt | Default marrow ms | GQA PyTorch ratio | llama.cpp ratio | vLLM ratio | 900MHz GQA ratio |
|---:|---:|---:|---:|---:|---:|
| 512 | 111.818 | 1.379 | 1.871 | 1.922 | 1.341 |
| 1024 | 141.877 | 1.477 | 1.903 | 2.815 | 1.420 |
| 2048 | 224.052 | 1.490 | 1.859 | 4.543 | 1.429 |
| 4096 | 427.771 | 1.473 | 1.859 | 7.664 | 1.408 |

The 7.66x headline is a scheduling-inclusive vLLM comparison that does not hold for the fastest alternative (32.1% less latency) or demonstrate high-concurrency performance. At 512 tokens, default-clock compiled GQA prefill is 22.385 ms versus 22.715 ms for marrow. At fixed 900 MHz 4096-token total latency is 494.304 vs 695.754 ms. vLLM lacks a locked-clock result. There is no evidence that Blood alone explains these ratios. GPU kernels, memory layout, graph capture, scheduling and precision must be controlled. Short generated sequences and synthetic training trajectories are not long-horizon intelligence or final convergence tests. The published [methodology](https://github.com/codepawl/marrow/blob/v0.3.10/docs/benchmark-methodology.md) distinguishes relative L2/cosine, reference loss trajectory, execution tiers, wall timing and device timing; it explicitly excludes invalid comparisons.

## Candidate experiment (not preregistered, not run)

1. Review pinned Blood toolchain and Marrow CPU build/dependency scripts. Build only in an isolated disposable environment with approved resources and pinned identities. No unreviewed execution.
2. Use an authored tiny recurrent-depth classifier/state machine with shared fixed weights, and identical inputs, precision, output contracts and loop counts in scalar exact reference, existing Rust/Python harness, and Marrow. Hold out lengths, invalid shapes, reset/replay and mutated weights. Measure all transition and terminal outcomes, deterministic checkpoint reload and retention, and reject mismatched states even if outputs match.
3. Measure CPU, RSS, startup, whole request and edit-check-test cycle separately; count setup, failures, verification, and accepted outcomes. Compare against pure exact Rust and optimized tensor baseline, not just eager PyTorch. Only after parity, test locally available real checkpoints with matched tokenizer/weights and pinned prompts. GPU claims require matched hardware and separate prefill, decode, end-to-end and concurrency comparisons.
4. Explore Lean/Verus proof of shape, allocation bounds and packed integer arithmetic with implementation correspondence via test vectors. Rust remains trusted orchestration and authority boundary; numerical backend is replaceable. No claims of formal verification or full PyTorch compatibility.

Recommendation: high-priority competing ML execution backend, not a replacement for the verified control plane. Separate agent feedback-loop performance from numerical execution performance.
