# Authority leases, judged reuse, communication and capacity admission

Primary-paper reviews, 2026-12-27 UTC. Author-reported, not locally reproduced. These mechanisms address different boundaries.

## When Can a Disconnected Agent Act? Budgeted Policy Leases and Safe Abstention Under Stale State

[Primary source](https://arxiv.org/abs/2612.41317v1), Abstract; Proposition 1; §III.A–B; Theorem 3.

Lease gate certified 92 allows, 183 denies and zero false authorizations, vs stale cache 136 false allows and fail-closed no allows. Leases blocked 13/78 attempted policy updates. Factored solver 30.84 ms outperformed semantic ACFI 50.25 ms despite DIQ 477.39 ms.

**Boundary:** Authority must enforce leases atomically, clock and scope must be trusted, effect-side guard is separate; no instant unilateral revocation under unconditional offline commitment. Synthetic scripted proposals and tree-shaped independent modules, not real tool effects or LLMs. Denial-weighted objective may maximize certified denials rather than progress.

**Cost:** Solver timing excludes production authority and tools; blocked policy changes are a separate cost.

**Next experiment:** Test exact scoped lease validity and live effect-side authority separately; check expired, foreign-action and revoked credentials.

## Judge Before You Reuse: Experience Management with Decision Models for LLM Agents

[Primary source](https://arxiv.org/abs/2612.38590v1), Algorithm 1; Tables I–II; §III–IV.

With target attempts, SkillFlow raw history 44% vs EMA 86%; without target attempts 26% vs 52%; unrelated families 21% vs 29% paired interval includes zero. AppWorld EMA 72.0%, ACE 74.4%, EMA+SI 79.8%; total reported costs $0.266/$1.578/$0.327 per task respectively.

**Boundary:** Baselines lack verifier outcomes that EMA receives; EMA can attach passing code; self-hosted 12B decision model not billed. Same 20 SkillFlow targets reused. Restored unverified advice possible. Changing requirements not tested; not authority certification.

**Cost:** Include self-hosted judge, package construction, retries and source retrieval before comparing full system.

**Next experiment:** Match verifier access in baseline, hold out workflow families and revisions, test simple exact predicates before learned judge.

## Learning Efficient Linguistic Protocols for Agent Communication

[Primary source](https://arxiv.org/abs/2612.39676v1), Abstract; Table 1; §4–5; Limitations.

Average 64.1% output-token reduction vs Base with largely preserved reported performance. DiffusionGemma tokens per denoising step +74%; speculative tokens accepted per verification +8–22%. One MARBLE research example 6132→1546 total tokens at equal 4.3 score.

**Boundary:** LLM judge scores for three MARBLE tasks; optimization needs receiver reasoning traces and accelerator metrics, costs omit protocol prefill under cache assumption. Reasoning length is imperfect proxy. No wall energy or end-to-end deployment measure; no guaranteed semantic preservation.

**Cost:** 15 optimization iterations, Gemini 4 Argon reflector, total output tokens not full compute cost.

**Next experiment:** Compare fixed typed concise records, plain brevity instruction and learned protocol at identical independent task correctness and total sender/receiver compute.

## Understanding and Preventing KV Capacity Driven Metastability in Agentic LLM Serving

[Primary source](https://arxiv.org/abs/2612.38927v1), §3; Table 1; real-system case study and appendix.

Traces have median prefix reuse 98% and 95%; burst real system TTFT SLO attainment collapsed to zero after burst without admission; RampMeter dipped to roughly 65% during burst and recovered to about 90%.

**Boundary:** Calibrated simulator omits some framework overhead; relative performance emphasized. SLOs set 5× unloaded latency; observed case not universal stability theorem. Production traces replayed with controlled arrivals; queued sessions and forecast error matter.

**Cost:** Admission intentionally delays new sessions; count total accepted jobs, queue time, recomputation and allocation.

**Next experiment:** Replay small trace under fixed RAM with uncertain session growth; compare LRU, static limits and demand-aware admission at matched job quality.

## ATLAS-Scope supplemental review

[Primary source](https://arxiv.org/abs/2612.40629v1), Tables 4–5 and 14–15. Existing catalog record P-atlas-scope retained. Strict evidence compilation on 480 tasks yields 0% attack success but only 31.15% authorization recall; clarification yields 100% recall and 0% attack success. Frozen 120 attack/120 benign candidates: tool allowlist plus source binding admits 3 attacks, 64 benign; scope gate 0 attacks, 46 benign; clarification 0 attacks, 75 benign. The frozen clarification variant assumes requested permission is always granted, an optimistic bound. A separate native tau-bench test has 2/80 security violations after gating and 22/40 benign success vs 40/80 and 26/40 baseline.

**Local implication:** distinguish historical evidence from current authority, bind receipt to immutable action, require predecessor-generation closure and current write authority for retries, and model dispatch-time enforcement explicitly.
