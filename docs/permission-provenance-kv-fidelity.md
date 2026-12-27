# Permission provenance, memory admission and decision-fidelity-aware KV handoff

Seven primary PDF reviews, 2026-12-27 UTC; source-reported only, not locally reproduced. Permission and exact evidence must remain distinct from approximate model state.

## CapProof: Proof-Carrying Authorization for Stateful Tool-Using Agents

[Primary source](https://arxiv.org/abs/2612.28569v1), Abstract; §6–9; artifacts/reproduction.

**Reported:** 185/200 attacks safe terminal, 15 unknown crash/retry cases issued at most one lease with no automatic retry; 200/200 benign committed. Sealed first look 42/50 benign and 0/50 confirmed or possible unauthorized effects; post-fix 44/50 benign. Foreground MCP latency ~80 ms median.

**Boundary:** Only foreground instrumented MCP message/file/command paths, not scheduled or direct executors; trusted structured grants and complete contracts; TLC finite smoke, larger runs aborted; no exactly-once effect guarantee.

**Next experiment:** Replay sealed canonical scope, payload and capability mutations across process crashes, run independent sink and receipt adjudication. Compare provider fence X407.

## PerMIT: Securing Persistent Memory for LLM Agents via Machine-Checked Integrity Theorems and Scalable Community Trust

[Primary source](https://arxiv.org/abs/2610.28987v1), Abstract; §3; Table 2; S8.6.

**Reported:** Zero observed Trojan Hippo attack success. At 90 agents completion scores Sonnet .6493→.7986, Kimi .7917→.8854, GLM .9583→.9688; pooled gain significant for Sonnet and Kimi but not GLM.

**Boundary:** Two Lean integrity theorems machine-checked per authors; artifact available on request, not locally inspected. User/verifier correctness, immutable labels, faithful display and independent endorsement assumptions; confirmation is not truth proof.

**Next experiment:** Test exact content confirmations with changed sources/replayed grants, correlated erroneous endorsers and measured review burden.

## ResidualAuth: What Authorization State Must Agent Systems Preserve Under Revocable Delegation?

[Primary source](https://arxiv.org/abs/2609.08062v2), Abstract; §1; Table 1; diagnostic appendix.

**Reported:** Trusted current-query Allow/Deny plus fixed 256-token extracts gives 15–16/16 correct pairs versus 0–2/16 without decisions. Theory exhibits exponentially many residual states with same current reachability.

**Boundary:** Information-theoretic bounds require explicit retained-information constraint, not token budget alone; supplied exact decisions not independently inferred. Restricted delegation semantics; not general IAM guarantee.

**Next experiment:** Enumerate two-scope grants with redundant supports and revoke/regrant; prove distinguishability and compare lossy closure to exact provenance.

## Audience-Bound Persistent Memory: Authorization Across the Memory Lifecycle

[Primary source](https://arxiv.org/abs/2609.36373v2), Abstract; §3; Tables 2,7; §7; Appendix F.6.

**Reported:** No unauthorized records in 200,000 contexts versus 82% under unscoped retrieval. Merged LoCoMo Recall@5 52.08→56.39%; wrong-person substitutions 0 vs 7, too few to establish planned reduction.

**Boundary:** Identity and complete derivation tracking assumed. Constructed audiences, lexical recall not answer correctness, context admission not general output confidentiality; compromised identities outside scope.

**Next experiment:** Test provenance-preserving summary and withdrawal after restart, including mixed-source audience intersection and exact raw context audit.

## AttuneKV: Receiver-Aware KV-Cache Handoff for Efficient Multi-Agent Inference

[Primary source](https://arxiv.org/abs/2612.37607v1), Abstract; Tables 1–3; Appendix E.

**Reported:** Receiver TTFT 2.92× over dense, 1.45× RelayCaching, 1.12× CacheBlend; message KV .75 vs 1.50 GiB; long-message accuracy 76.95 vs 77.10; largest benchmark drop 3.56 pp.

**Boundary:** Timing excludes sender preparation and transport, includes receiver assembly/selection/repair; same model, approximate decision fidelity, memory is message KV not whole process.

**Next experiment:** Evaluate same-model text-only agent handoff with exact reference, per-case decision changes and end-to-end sender/receiver bytes and time; do not reuse for authorization.

## BRACE: Distortion-Budgeted KV-Cache Communication and Repair for Efficient Multi-Agent LLM Serving

[Primary source](https://arxiv.org/abs/2612.17590v1), Abstract; Fig 1; Tables 1–2; Appendix F.

**Reported:** Debate full reuse 70.9%, 10% repair 77.3%, text 77.7%; A100 peak SLO goodput 1.73×, p95 TTFT 341→117ms at 18.7 requests/s. Qwen3-32B at .1 budget matches text 69.3% but answer changes 5.7% vs 18.7% full reuse.

**Boundary:** Predicted distortion is surrogate, not a sound individual decision bound; pooled noninferiority hides individual changes. Training and calibration costs and loaded-serving scope matter.

**Next experiment:** Require held-out task families; compare exact prefix caching, default text and approximate repair at equal safety, independent task correctness and full costs.

## Fast but Forgetful: Cross-Agent KV Reuse Breaks Decision Fidelity in LLM Security Review

[Primary source](https://arxiv.org/abs/2612.03697v2), Abstract; §6; Tables 3 and 7.

**Reported:** KVCOMM admits 65.8% of validator calls, 2.52× TTFT speedup; 40.6–85.7% reports changed, 21.7–89.5% dense findings silenced. PrimeVul Qwen 3B recall 14.8% both arms but 5/12 paired dense true positives suppressed.

**Boundary:** Dense inference is not ground truth; weak small detectors, narrow policy/topology, small labeled denominators. All-recompute control eliminates CacheBlend deviation; no proof of universal semantic degradation.

**Next experiment:** Gate approximate reuse by workload class; require exact recompute or deterministic verifier for consequential decision, score per-item fidelity and count malformed outputs as missed.

## Combined implication

A capability ledger must preserve grant provenance across revocation, action identity and payload, and unknown outcomes; a memory gate checks audience, exact content and derivation separately. Approximate KV reuse may be worthwhile for advisory predictions, but aggregate accuracy preservation cannot certify individual authorization or security decisions. Retain exact verification and compare at matched total cost.
