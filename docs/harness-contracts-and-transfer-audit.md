# Verified harness contracts and transfer-level provenance

Primary-source scan 2026-12-28. Four pertinent preprints; findings below are source-reported, not reproduced. They substantially narrow the proposed [Rust/Lean runtime](verified-compound-ai-spec.md) opportunity: formal contracts around existing harnesses are an active field, not an unoccupied category.

## KiroLean: contract-driven harness repair

[Kharkov et al., arXiv:2612.33911v1](https://arxiv.org/abs/2612.33911v1), §§II–V, Table I. Five core and 14 supplemental Lean models for KiroCrew, 39 catalogued contract targets, six distinct reproduced findings and two merged fixes reported. Work includes stale permit release, cancellation across job lifecycle, access classification and context accounting. Separate termination/cancellation from external effect reconciliation. Their workflow uses executable abstract models, proof or counterexample, differential state comparisons at suspension points, directed reproduction, repair and independent scope review. Model proofs do not certify the production patches. Only three of six cancellation counterexamples reproduced; 6,300 tool-classifier output comparisons reuse 700 inputs per run. No matched test-only baseline, cost/human-review measurement or complete released artifact; no claim of whole-harness verification. Lean 4.28.0 and pinned source revisions, artifact packaging pending.

**Lab action:** adopt a contract catalog with explicit model assumptions, reachability witness, independent reference, failure reproduction, actual patch and revision-linked proof as separate evidence. For shared receipts, model revocation before/after observation and release, including stale authority, without confusing tested implementation correspondence with a refinement theorem.

## TAP: institution-authored contracts, replaceable guards

[Shao et al., arXiv:2612.19882v1](https://arxiv.org/abs/2612.19882v1), §§2–3, Fig. 4/Table 1. Tool-call reference monitor generated from audited Lean contracts, with a proof of the abstract guard and differential tests of its translated DeepSeek-Harness plugin. On 680 held-out SOPBench tasks (271 should-succeed, 409 should-deny), 20 development examples per domain, three trials with each of two models and conditions, guarded runs have 100% measured executed-call constraint satisfaction (4,080 runs).

Macro-average over seven domains:

| Model | Compliant task completion all three trials | Compliant completion mean single run |
|---|---:|---:|
| DeepSeek-V4.1-Flash | 56.2% → 85.2% | 71.2% → 88.2% |
| Qwen4-35B-A3B | 56.5% → 80.4% | 71.8% → 85.4% |

Library completion and some best-of-three completion rates decline. Blocked attempts are excluded from executed traces; no shell/filesystem/web route, reasoning off, version-pinned harness, business API fixtures only. Proof covers guard given formal contract/state, not semantic correctness of human requirements, omitted effect paths, live provider atomicity, or implementation correspondence for all inputs. Do not generalize to legal compliance or real enterprise deployment. No full-system compute/authoring cost comparison established.

**Lab action:** SOPBench deserves public artifact/contract/license review before running a benchmark. Compare the verified guard with a typed deterministic monitor and same model/budget, report executed violations, denied attempts, false holds and compliant accepted results separately. Test change of policy and delayed effects, not just lookup-time rules.

## State-transfer audit: trust and state across context boundaries

[Shah and Kathrotia, arXiv:2611.23346v1](https://arxiv.org/abs/2611.23346v1), §§IV, IX, XI, Tables IV–V. Python reference middleware records provenance/labels, rewrite differences, durable approval counts and snapshot-to-KV bindings across eight transfers. Across 240 controlled trajectories (120 clean, 120 injected errors), ordinary lifecycle spans detect 23.3% of violations with 35% false positives, tool logs detect 16.7% with zero false positives, deterministic transfer audit detects 91.7% with zero false positives, full schema 98.3% with zero false positives. Full attribution 98.3%, without lineage 48.3%. On 20,000 wrapper invocations average record 524 B; seven transfers median 12.5–22.1 µs, compaction 81.6 µs. Semantic checks' model cost and recall on real data unmeasured; controlled fault construction and hidden KV state limit production generalization. Records can contain sensitive data, thus access controls/retention needed.

**Lab action:** bind exact evidence identity and authorization to transfers, not just effect calls. Design an immutable scoped receipt record and verify current read permission before replay. Keep cached context/KV and derived memory revision-aware; never let restoration of local state roll back remote effects. Compare against effect-only logs and independently inject missing stale provenance.

## Leanified Hoare Logic: reduce verifier-generation cost

[Pichardie et al., arXiv:2612.19763v1](https://arxiv.org/abs/2612.19763v1), §§6–8, Tables 5–6; [paper-linked source](https://github.com/facebookresearch/leanified-hoare-logic). Agent proposes kernel-checked proofs using operational semantics, Hoare triples, weakest preconditions or verification-condition generation (VCGen) over a restricted formal language. Same model/tool budget within each benchmark; iterative checker feedback, one sample per task/method, failed verdicts counted as failures.

Textbook-83 at five checks: VCGen 80.7%, direct semantics 57.8%; at 25 checks 96.4% vs 89.2%. SVD-100 at 25 checks: weakest preconditions 90%, direct semantics 78%, VCGen 85%. CLIB-106 at 50 checks: WP/VCGen each 65.1%, direct semantics 58.5%; costs closer on the common solved subset. For largest Textbook programs, common solved set mean tokens VCGen 101k vs direct 181k, but median checker heartbeats 34k vs 12–13k for other methods. On three different concurrency examples, rely-guarantee reduces successful gcCoarse proof cost from 2.75M to .10M tokens, but including a failed infrastructure attempt makes the latter 2.2M; not a general 27× saving. Only translated restricted semantics, not Rust compiler/FFI proofs; code artifact not executed.

**Lab action:** introduce small compositional obligations only where repeated proof cost dominates; compare direct transition proof and generated obligations under matched all-attempt budgets. Record kernel checks, token costs, proof assumptions, failure, and implementation evidence separately. Reusable specifications plus proof techniques can be a product component, not merely prompt templates.

## Proposed differentiation

TAP, KiroLean and LHL overlap strongly with the proposed runtime. Prefer an interoperable **contract-and-receipt layer** that wraps existing agents and supports versioned policy, exact provider evidence, uncertainty-preserving recovery, independent acceptance, cost/effect accounting and state-transfer provenance. Do not build a new general-purpose assistant or claim first formal agent harness. Start with the existing X415 opaque-provider fixture; compare cached settlement replay to a current-grant evidence gate, then integrate protected contract packaging and typed model adapters. Preserve independent proof/check artifacts and count both correct holds and missed authorized work.
