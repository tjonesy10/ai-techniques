# Verified compound AI: competitive landscape

Reviewed 2026-12-27. Maintainer's question: could Rust and Lean underpin a successor to PyTorch, and what opportunity remains? This is a source review and design hypothesis, not a claim of novelty or local benchmark. Existing inference engines are potential backends as well as competitors. The scope is text/code, structured data, continual learning, long-running work and independently accepted outcomes per resource unit.

## Competitor map

| Project | Existing capability | Boundary / proposed role |
|---|---|---|
| [PyTorch](https://pytorch.org/), [Burn](https://github.com/tracel-ai/burn), [Candle](https://github.com/huggingface/candle) | General tensor/autodiff or Rust-native ML frameworks | Reuse reference implementations, trained checkpoints and optimized kernels; do not rewrite general training first. Rust is not automatically faster than native kernels invoked from Python. |
| [Luminal](https://github.com/luminal-ai/luminal), [tinygrad](https://github.com/tinygrad/tinygrad), [Apache TVM](https://github.com/apache/tvm), [IREE](https://iree.dev/) | Graph compilation and optimized execution | Compare compilation and target portability; graph optimization does not itself certify agent outcomes. |
| [SuperTensor-lean](https://github.com/lambdaclass/supertensor_lean) | Lean-constructive graph rewrite and extraction, emits C/Rust/CUDA, README reports 12 ONNX operations, 48 proved rules, 17 constructors | Closest direct competitor for proved tensor rewrites. Abstraction and code-generation trust boundaries differ from actual floating-point hardware execution. |
| [TorchLean](https://github.com/lean-dojo/TorchLean), [Tyr](https://github.com/ranvier-labs/tyr) | Formal tensor specifications, neural network modules, typed tensor interfaces to LibTorch | [TorchLean trust boundaries](https://github.com/lean-dojo/TorchLean/blob/main/docs/TRUST_BOUNDARIES.md) separate formal results from native kernels/importer; a typed foreign handle is not a proof of its contents. |
| [TensorRight](https://github.com/ADAPT-uiuc/TensorRight) | SMT-checked graph rewriting; README reports 28 of 43 TASO axioms verified | Verify transformations within stated shape/rank assumptions. |
| [TensorLean](https://github.com/TensorLean/TensorLean) | Formal checks on real kernels; [paper](https://arxiv.org/abs/2612.05654) reports 66 distinct bugs across 888 instances among 2,078 kernel instances (1,180 verified); later repo count differs | Kernel verification is essential, but does not prove arbitrary graphs or user intent. |
| [Mirage](https://github.com/mirage-project/mirage), [KernelAgent](https://pytorch.org/blog/kernelagent-hardware-guided-gpu-kernel-optimization-via-multi-agent-orchestration/), [KernelEvolve](https://arxiv.org/abs/2512.23236), [AutoKernel](https://github.com/rightnow-ai/autokernel) | Search, differential checks or scoped algebraic equivalence, automated kernel tuning | Reuse candidate exploration; require immutable reference correctness/quality/resource gates. |
| [Aeneas](https://github.com/AeneasVerif/aeneas), [Anneal](https://github.com/google/anneal) | Rust-to-formal reasoning pathways | Safe-Rust extraction and explicit FFI/platform assumptions; unsafe, concurrency and real-world effects need their own evidence. |
| [DSPy](https://github.com/stanfordnlp/dspy), [Lean4Agent](https://github.com/RickySkywalker/Lean4Agent) | Empirical LM program optimization and structured workflow proofs | Existing workflow optimization and conditional guarantees; see [agent verification review](formal-verification-agent-systems.md). |

## Inference engines are a separate competitive layer

The user supplied [eesel's November 25, 2026 comparison](https://www.eesel.ai/blog/llama-cpp-alternatives). It is a commercial editorial survey, not a controlled cross-engine benchmark. It usefully separates actual inference engines from local interfaces and deployment layers. Do not treat its star counts, speed claims or rankings as measurements. Source documentation corroborates the following:

| Engine / platform | Workload | Research use |
|---|---|---|
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | Portable native CPU/GPU inference with GGUF | Existing CPU baseline; preserve Dory and Inkling reproducible configurations. |
| [mistral.rs](https://github.com/EricLBuehler/mistral.rs) | Rust SDK and server, native Inkling 2 Mini support advertised, multiple models, quantization, prefix caching and paged attention | Highest-priority Rust engine candidate. Directly compare model support, inference/agent control boundaries and embedding integration. |
| [vLLM](https://docs.vllm.ai/en/stable/) | Paged attention and continuous batching | Concurrent GPU-serving baseline, not a claim of faster single-user CPU inference. |
| [SGLang](https://github.com/sgl-project/sglang) | High-throughput serving and shared-prefix optimization | Compare agents with overlapping context, cold vs warm prefixes and concurrent workloads. |
| [MLX-LM](https://github.com/ml-explore/mlx-lm) | Apple Silicon inference and adaptation | Hardware-specific comparator; no Mac measurement currently authorized or performed. |
| [ExLlamaV3](https://github.com/turboderp-org/exllamav3) | Consumer GPU inference and flexible quantization | Quantized single GPU comparator, with exact quality/format accounting. |
| [TensorRT-LLM](https://github.com/NVIDIA/TensorRT-LLM) | Optimized NVIDIA inference | Vendor accelerator baseline, not portable CPU baseline. |
| Ollama, LM Studio, Jan, LocalAI | Local app/API/model management and backend selection | Compare usability, packaging and deployment separately from actual inference kernel speed; not necessarily independent engines. |

mistral.rs is particularly relevant: its upstream README advertises native looped Inkling 2 Mini (NVFP4/MXFP8), per-request LoRA, multiple loaded models, a text diffusion backend, strict tool grammar, persistent sessions and Rust embedding APIs. Its published v0.8.2 benchmark compares UQFF q8 to GGUF Q8_0, not identical quantized weights. For Gemma 4 E4B on H100 SXM it reports 26,220.6 vs 11,702.1 prefill tok/s and 223.1 vs 183.0 decode tok/s. But its BF16 Gemma 4 26B-A4B prefill on B200 reports 3,467.3 vs vLLM 28,532.8 tok/s. These are publisher-reported throughput figures, averaged over different lengths (128–16,384, decode 256); no same-output, energy or application outcome claim follows. Native Inkling weight requirements may exceed our CPU-only worker RAM; do not assume compatibility with the previously tested IQ1_S artifact. Check exact model/quantization support before any download or build. No external code executed or paid GPU used here.

## December primary-paper map

The arXiv/alphaXiv search and targeted primary PDF review found these adjacent advances. Numbers are authors' reports, not reproduced.

- [KCert, 2612.18795v1](https://arxiv.org/abs/2612.18795v1): Rocq-verified MLIR GPU transformation library, applicability checks before compilation, search over compositions of proved passes. 96 passes built from 250 KernelBench kernels; authors report geometric speedups up to 2.10x eager and 1.42x torch.compile, and 25 held-out checks with 30–41% lower API cost. Trusts faithful MLIR semantics/printer and downstream compiler; scope is kernel transformations, not an agent runtime. This is strong direct competition for verified agent-directed kernel optimization.
- [Revolta, 2612.14258v1](https://arxiv.org/abs/2612.14258v1): shared typed expressions/event graphs across GPU/accelerator ISAs, canonicalization and Lean proofs/error bounds. 841 checked instances, 72/72 tested fused matmuls, bugs in 111 kernels, 28 accepted fixes (22 merged and six accepted). Tensor contents symbolic but launch configuration and scalar shape/stride arguments fixed. Acceptance/rejection/unknown is not a universal guarantee.
- [AGEN-Compiler, 2612.29913v1](https://arxiv.org/abs/2612.29913v1): agents construct reusable mapping backends and performance models instead of regenerating each kernel. Gemmini ResNet18 author speedup 1.40x over directly generated code; expert-guided Trainium2 compiler handles 28 held-out shapes without tuning after constructing 14 kernels, two model timings 0.90–1.13x vendor performance. Not a formal proof of correctness; distinguish expert-guided from autonomous runs.
- [AI agent governance with formal verification, 2612.19882v1](https://arxiv.org/abs/2612.19882v1): translates institutional procedure into Lean, checks that a guard permits exactly compliant operations, and plugs the guard into pre-tool mediation. 680 held-out tasks across seven SOPBench domains, three trials; source-reported compliant completion DeepSeek-V4.1-Flash 56.2% to 85.2%, Qwen4-35B-A3B 56.5% to 80.4%. Translation to executable plugin was differentially tested, not fully proved. All actions must be mediated and policy/observed state must be faithful. Formal procedure compliance is not legal compliance.
- [RACER2, 2612.32508v1](https://arxiv.org/abs/2612.32508v1): cross-vendor symbolic kernel equivalence checking with canonical expressions and concolic paths using Z3/SymPy. Authors report 13 new AMD/AWS official kernel bugs. Completeness is traded for tractability; scope is kernel verification rather than orchestration.
- [FloatLib, 2609.19352v2](https://arxiv.org/abs/2609.19352v2), [code](https://github.com/lean-dojo/FloatLib): formal floating-point representations (including MX/NVFP4), rounding, block quantization and error bounds; common specifications for kernel and compiled reduction algorithms. Author 44–88x improvements in their proof computation kernel and median 24x vs Flocq vm_compute for completed comparisons, >100M numerical agreement cases. These are not AI inference speedups. Formalized quantizer semantics do not verify the full torchao implementation or all IEEE2019 operations.

Further leads, not reviewed here: [2611.22844](https://arxiv.org/abs/2611.22844) graph superoptimization; [2606.10937](https://arxiv.org/abs/2606.10937) compiler provenance; [2611.04447](https://arxiv.org/abs/2611.04447) PTX semantics in Lean; [2612.14168](https://arxiv.org/abs/2612.14168) LePallas; [2610.24548](https://arxiv.org/abs/2610.24548) Lean/VerCors kernel verification; [2612.19713](https://arxiv.org/abs/2612.19713) certified C compiler typed SSA; [2611.21084](https://arxiv.org/abs/2611.21084) CompCert4Lean; [2611.33817](https://arxiv.org/abs/2611.33817) SentryWard.

## Research opportunity and falsification

No comprehensive verified Rust+Lean PyTorch successor was established by this survey. That does not prove one does not exist. The differentiated proposal is a **verified compound AI execution compiler**, not another dense-tensor framework: typed intermediate representation for neural, symbolic, retrieval, decision, memory and agent operations; Rust host runtime; Lean proof of bounded state transitions and transformation contracts; reusable inference backends; source/authority/budget/revision-aware durable receipts; independent empirical tests for quality and numerical effects not proved.

A proof should state exactly what it promises: e.g., no duplicate publication in a model under explicit assumptions, not that all generated answers are correct. Use verified rewrites where possible and bounded numerical/differential checks elsewhere. Never permit an optimization or agent to alter its own acceptance gate. An unproven rewrite, unsupported operator or unverifiable external effect must be visible and may fall back to a trusted reference.

First tranche:
1. Define a small typed execution IR and reference evaluator for a real text workflow with retrieval, model proposal, exact verifier and revision-bound action. Start from existing X397 accounting and X376 fencing, not a new monolithic framework.
2. Compare existing Python/reference, idiomatic Rust and Rust + Lean-backed checking on the same traces and fault mutations. Formalize state transitions; test implementation refinement, restart, concurrent retry, stale scope and cost accounting independently. Include build/proof/maintenance overhead.
3. Compare llama.cpp and mistral.rs using the same pinned checkpoint and tokenization when supported, fixed prompt/readout/loop budgets. If identical quantization is unavailable, mark the comparison as system-level quality/resource tradeoff. Use CPU first; GPU only with authorization.
4. Compare cold/warm cache, single and concurrent requests, actual model outputs, independent task success and exact side-effect outcomes. Include CPU-seconds, wall time, peak RAM, verification overhead, failed attempts and p95 latency; do not infer wall power. Freeze workload and acceptance first.
5. Only after a useful measured gain, extend to proof-checked graph/kernel transformations (SuperTensor-lean/KCert/FloatLib as foundations) and engine selection. Keep exact state/provenance independent of model internals.

The hypothesis fails if ordinary typed orchestration plus current engines is equally correct and cheaper, formal certificates cannot be tied to runtime execution, or extra complexity erases the savings. No advantage over the surveyed tools is claimed.

## OpenFactory (December 28 review)

[OpenFactory review](openfactory-review.md) identifies an existing project-level workflow, multi-CLI worker selection and audit interface. Treat it as a practical comparison or adapter, not a formally verified effect boundary. Use measured accepted results and independent checks rather than mandatory duplicated reviews.

## Noether (December 28 review)

[Noether](noether-review.md) is a concrete JAX-to-Lean route for numerical contracts: traced typed IR, generated theorems, correspondence tests, and opt-in operation-level rounded arithmetic. It is not a PyTorch replacement or a verified agent runtime. Its trust boundary and explicit failed property in a trained neural example are instructive. Reuse its approach as a numerical contract layer underneath the Rust host, with proof applicability and runtime correspondence enforced separately.

## Rakazo (December 28 review)

[Documentation review](rakazo-review.md): existing self-hosted assistant, model selection, sandbox abstraction, routines and group chat. Useful as a delivery surface or adapter baseline; human/model approval and sandbox provisioning do not establish formally checked authority, recovery or semantic equivalence. Keep the runtime's verification and durable effect handling independent.

## KiroLean, TAP, state-transfer audit and Leanified Hoare Logic (December 28 scan)

[Primary-source comparative review](harness-contracts-and-transfer-audit.md): contract-mediated agent governance and Lean-assisted harness repair are already established research directions. TAP's held-out compliance and KiroLean's reported merged fixes are important comparators; neither establishes whole-system production refinement. Differentiate with durable evidence, scoped reconciliation, current authority, semantic acceptance and interoperable contracts rather than claiming a first formally verified agent harness.

See [Ult Rust/Lean inference review](ult-rust-lean-inference.md) for the corrected RTX 3060 benchmark evidence, abstract proof scope and runtime correspondence opportunities.

## Hugging Face Transformers (December 28 review)

[Source review](huggingface-transformers-review.md) identifies a complementary pinned PyTorch model-definition reference, including native Dory and Inkling2 loop models. Reuse it for model/cache-level differential testing instead of reproducing the research ecosystem in Rust. Its cache API illustrates architecture- and version-specific rollback requirements; model definitions do not establish verified agent authority or end-to-end correctness.

## Hugging Face ecosystem (December 28 review)

[Integrated reuse map](huggingface-ecosystem-map.md) identifies model/training/export components and direct adjacent coordination competitors (Agent Manager, msgboard, Funes, Relore, SmolSwarm). Practical delivery and memory infrastructure already exists; differentiate at checked intent, authority, effect settlement and efficiency rather than recreating a message board, terminal manager or model training framework.

## Future AGI and TrajectDB

[Architecture/source review](future-agi-trajectdb-review.md) identifies a direct adjacent Rust trajectory database and an open-core evaluation/simulation platform. Reuse trace transport, offline diagnostics and scenario interfaces where measured value justifies them; do not replace exact authority, provider fencing and independent verifier contracts with replay plans or aggregate eval scores. The platform's enterprise features and model services have separate licensing/access requirements.
