# Non-autoregressive and multi-team systems: first evidence review

2026-12-25 UTC. Findings are **source-reported, not reproduced**. Original PDFs retrieved via alphaXiv; code availability checked separately. No measured wall power or equivalent-cost conclusion.

| Mechanism | What authors measured | Important failure or caveat |
|---|---|---|
| [DiffResearch](https://arxiv.org/abs/2610.28909v1) | Same scaffold on H200, comparable 26B-A4B AR and diffusion models: 71.45 s vs 11.89 s mean across 100 research tasks; RACE similar. First parseable decomposition 243.4 vs 484.9 ms median. | Fast mode did not reduce total time further. Of 50 sampled claims across 10 reports, only 14 fully supported, 26 unestablished. Models differ in training; hard facts require evidence. |
| [Looped diffusion carries](https://arxiv.org/abs/2612.24815v1) | 170M model at T=1024, 40→16 block passes/step while PPL improves 49.3→42.4 with vertical carry; with Soft-Masked 34.1. 1.3B SCMDM GSM8K 23.1% at 32 passes/step vs 21.2% at 80 without reuse. | At T=8, vertical reuse worsens PPL 185.9→292.6; different reuse variants win across tasks. Block passes are not measured wall time or power. |
| [AgentEcho](https://arxiv.org/abs/2612.24280v1) | Gemma 4 E4B hidden-profile average vote accuracy 30.0→93.8%, tokens 26.7k→22.7k per decision; Reveal-All 78.5%, 30.9k. | Artificial evidence asymmetry, exact fingerprints only identify identical representations. A repeated claim may not be independent, and a unique claim may be wrong. |
| [OpenTeam](https://arxiv.org/abs/2612.31619v1) | 1/8/32 Qwen3.8-27B agents achieve 21.7/37.0/43.2% of pandoc tests in 6 hours, 128 reach 53.3%; Opus alone 35.2%. | 32 agents take 2.1× output tokens to equal single-agent score on pandoc. PlanCraft drops 107→94/117; cppcheck worsens. Wall-clock match ≠ compute match. |

## Design implications

1. Use non-AR outputs early only at interfaces where the downstream checker establishes adequacy. Valid JSON, confident logits or agreement are not evidence.
2. Retain latent states only with explicit freshness and quality checks. Different denoising depth regimes can reverse a gain.
3. Send scoped evidence identifiers/versions first; request only what the recipient lacks, then bind each evidence unit to independent origin, current validity and access. Distinguish identical content from multiple independent observations and from paraphrased copies of one origin. Don't reveal protected holdings to unauthorized agents. Disagreement should trigger a source check, not a larger vote.
4. Scale teams by independently testable work units; select single-agent or deterministic routines for tightly coupled work. Track the full work and message budget, including coordination and recovery.
5. A practical first reproduction is a bounded, exact-checkable multi-group evidence transport experiment. Compare full forwarding, content dedup, origin/version-aware inventory and flat union, with repeated sources, independent corroboration, retractions and stale receipts. Do not present simulated workers as LLMs. Later test on pinned external AgentEcho tasks and a small real model. For non-AR, check reproducible small checkpoint and actual CPU speed before porting the full GPU research pipeline.

Implementation leads: OpenTeam and AgentEcho GitHub refs recorded in the artifact ledger, repository metadata checked; code has not been executed. DiffResearch paper URL not confirmed through connector; looped carry checkpoint not found. Do not provision their reported hardware.
