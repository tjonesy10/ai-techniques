# Blood and Autolith: a faster verified engineering loop?

Reviewed 2027-01-01. Blood is a promising experimental backend, not a demonstrated replacement for Rust or Lean. Autolith is a relevant example of programmable, persistent agent state. Neither is an adopted runtime for this repository.

## Primary evidence

- [Blood source, pinned c792b811](https://github.com/anomalyco/blood/tree/c792b811deabea2e57c9cb635cf8b2a4985a74c7): native/Wasm compiler, lexical ownership, explicit effects, typed failures, refinement checks, replaceable providers, scoped concurrent tasks, property-test shrinking and finite-state model exploration. The incremental store tracks definitions, allowing unchanged checks and unaffected tests to be reused. The project describes a roughly 0.2-second check for a one-line edit in its own 3.6-million-line codebase; this is not a full rebuild or independent agent evaluation.
- [Benchmark repository, pinned 3834e197](https://github.com/anomalyco/blood-benchmarks/tree/3834e197aa3d716287d1f4e27a5f9e0a0bc3dbf5): the published table at this snapshot is generated from v0.0.17 receipts. The compile-scale panel is a synthetic linear chain of 50 packages, monomorphic functions, 1–3 sequential trials on a shared Linux VM. Batch Cargo is the comparison, not rust-analyzer. Debug information and test invocation differ in some rows. Numbers are exploratory.

| Operation, compile-scale panel | Blood | Rust |
|---|---:|---:|
| Leaf edit check | 77.84 ms | 541.2 ms |
| Mid-chain edit check | 80.53 ms | 7568 ms |
| Leaf edit dev build | 9480 ms | 742.9 ms |
| Leaf single test | 1056 ms | 667.3 ms |
| Cold release build | 62462 ms | 41805 ms |
| Unchanged workspace tests | 46.71 ms | 14182 ms |

The unchanged test comparison includes Cargo doctests and caches; it is not 304× faster test execution. The project lists individual wins and losses, including its own slower JSON extraction than yyjson under one protocol and slower numerical kernels than C on some tasks. Its [site](https://blood-lang.org/) describes 2.37× regex search speed versus ripgrep 14, 15× JSON filtering versus jq, and smaller Wasm output. These are specific tool/library results, not universal language speedups.

## Independent first-hand comparisons

These are independent authors' measurements, not runs performed here.

- [Capital & Compute](https://capitalandcompute.net/blog/blood-programming-language-tested/): generated 61k-line project, 10k functions, 200 tests. One-line edit: check 76 vs 265 ms (Blood vs Rust); dev build 465 vs 467 ms; suite 477 vs 994 ms. Strong evidence for check-loop potential, not for uniformly faster builds.
- [LaunchKudos](https://launchkudos.com/news/blood-vs-rust-go-benchmarks-tested): word count 344 vs 573 ms with default Rust hashing; faster Rust hash reduced its time to 431 ms. Edited rebuild 793 vs 242 ms Rust and 112 ms Go. Small numerical programs broadly comparable, not matched library implementations.
- [Rani Montagna](https://ranimontagna.com/en/blog/blood-e-rattle-contra-rust-go-e-node): small API first build 229 s vs 74 s Rust; edit rebuild 7.8 vs 2.4 s. On its simple workloads Blood did well in JSON parsing, while Rust had steadier tail latency. Different libraries, shared VM, and host settings make this an end-to-end stack comparison.
- [Rote Code Fraktion](https://www.rotecodefraktion.de/en/blog/blood-programmiersprache-rust-vergleich/): both languages rejected eight sample ownership errors. Matching allocator, integer overflow semantics and loop implementation removed many apparent performance differences. This is not a soundness proof.
- [Sulat](https://news.sulat.com/2026/12/11/blood-language/): independently compared tested bgrep/ripgrep search outputs by sorted hashes over a Linux source tree; literal search 207.4 vs 230.8 ms, file enumeration 25.3 vs 101.2 ms. Good specific evidence for bgrep, not proof of all command-line semantics.
- [Nex Group](https://www.nexgroup.agency/en/blog/we-test-blood-the-new-programming-language-for-ai-agents): built a small Wasm search module; native JavaScript search remained faster. Module size and working toolchain are useful observations.

## Verification boundary

Read the pinned [security policy](https://github.com/anomalyco/blood/blob/c792b811deabea2e57c9cb635cf8b2a4985a74c7/.github/SECURITY.md). It explicitly discloses ownership-checker gaps, trusted native code, runtime pre/postcondition checks rather than proofs, and unaudited cryptography/TLS. The project's [static proving discussion](https://github.com/anomalyco/blood/issues/1478) is ongoing, not a basis to claim general discharged contracts. The [cross-worktree cache discussion](https://github.com/anomalyco/blood/issues/6522) shows why cache trust and workspace isolation must be checked, not assumed.

Typed effects improve visibility and test isolation. They are not a complete sandbox or permission authority. Finite model checks prove properties only within the modeled transition system and bounds; the implementation/model relation remains a separate obligation. Keep Lean and TLA+ where they supply independent evidence. Never allow generated code to decide its own authorization or modify the verifier.

## Autolith

[Source pinned 3e74cf4a](https://github.com/lambda-symbolics/autolith/tree/3e74cf4a60e0472a80b43d125db968ecfa514cb3), with [architecture](https://github.com/lambda-symbolics/autolith/blob/3e74cf4a60e0472a80b43d125db968ecfa514cb3/docs/architecture.org) and [RLM documentation](https://github.com/lambda-symbolics/autolith/blob/3e74cf4a60e0472a80b43d125db968ecfa514cb3/docs/rlm.org). The SBCL live image unifies agent tools, code and state; durable conversation and continuation records, explicit recovery image, scoped shell execution, structured task coordination and bounded recursive inference are relevant. The architecture explicitly distinguishes guest configuration from the external supervisor boundary. No empirical gain in general reasoning, safe self-evolution, or recovery reliability was verified here. Do not run or grant credentials to the system merely to study it. 

Design transfer: let agents propose and revise narrow symbolic programs in an isolated workspace. Immutable authority, independent evaluation, source-revision checks, publication, resource budgets, and rollback remain outside the agent-editable program. Blood's explicit effects and deterministic provider replacement can help test that boundary; Lisp's live state illustrates an alternative to continual weight updates.

## Proposed independent experiment (not yet run)

Port one existing small revision-bound, read-only report-worker kernel to Blood, not the whole repo. Keep Rust reference, existing Python oracle and independent frozen test contracts. Stage only reviewed fixtures in an isolated workspace, no credentials, network, FFI, package install scripts, or deployment; pin compiler and standard library.

1. Use matched semantic inputs, effect/provider behavior, integer overflow, data structures, CPU target, optimization, debug-info and output formats. Check exact output and independent oracle parity before timing. Compare minimal kernel and full pipeline separately.
2. Predeclare clean build, fresh check, warm unchanged check, leaf edit, public signature edit, changed provider/source revision, affected test run, full test rerun, and release rebuild. Measure wall/CPU, peak RSS, artifact size, cache bytes and latency distributions with fixed repetitions and ordering. Include rust-analyzer for interactive checking and Cargo for batch builds.
3. Inject frozen defects: wrong source revision, stale cache, denied capability, wrong request/result binding, duplicate publication, crash/restart, and changed dependency. An external evaluator verifies every receipt and verifies warm results agree with forced clean checks. Invalidate only demonstrably affected work; cache hits cannot substitute for independence.
4. Separately compare agent edit→verification→repair on held-out tasks with matched agent/model/instructions, time and token budget. Report accepted correct changes per CPU-second and per token, authoring/review minutes and regressions, not line counts or agent agreement. Do not tune on the held-out judgments.
5. Adoption gate: zero incorrect/unauthorized releases, equal recovery and defect-detection coverage, exact equivalence to clean verification, and a repeatable improvement of at least 20% in end-to-end verified edit latency. Reject the language change if it only accelerates an unchecked intermediate metric. If needed, scope Blood to disposable helpers; Rust remains the trusted core and Python the ML research reference.

Current status: reviewed source and independent published timings; no local execution or adoption claim. Continue once a reviewable pinned compiler artifact and isolated test environment are available.
