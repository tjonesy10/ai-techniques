# Current state and next work

Checkpoint: 2026-12-26 UTC. This is a dated handoff, not a live execution dashboard. Inspect `main`, issues/PRs and JSONL records before using it. Update this file when critical dependencies or validated conclusions change.

Lab process additions: contemporaneous preregistration, evidence grades, a quality-cost frontier, replication audits X83–X87, local X78/X79 CPU measurements, and a generated static site. See [GOALS.md](../GOALS.md), [findings](findings.md) and [frontier](frontier.md).

Historical reverse-chronological notes were moved verbatim to [status-log.md](status-log.md). Current counts come from the ledgers and the generated [findings scoreboard](findings.md).

## Current state

- Ledger counts: run `python3 tools/build_findings.py --summary` or read [findings.md](findings.md). Do not copy older narrative counts forward.
- Publication and replication work: X83–X87, local CPU X78 speculative decoding and X79 GGUF quantization. Earlier work includes [X82](../runs/X82-dev-001/README.md): sequential arithmetic policy gradient versus supervised exact teacher and enumeration. Supervised beam8 52.93%/46.09% versus REINFORCE 19.73%/32.42% and learned baseline 18.75%/34.38%; exact scan 100% and faster on small retrospective timing. Previous RL checkpoint [X81](../runs/X81-heldout-001/README.md) remains: adaptive training reward increased at matched quota, but held-out routes tied simple margin; prefer margin.
- X80 retrospective contextual-bandit off-policy evaluation on X55 receipts. Doubly robust estimation reduced RMSE versus IPS under positive support; a direct model was best for one target; zero overlap required abstention. Not a new holdout or authorization result. See [X80](../runs/X80-dev-001/README.md). X76 and X75 are earlier authored RL MDP comparisons.
- Latest completed work: [X99](../runs/X99-heldout-001/README.md) MiniLM+BM25 nDCG@10 .86507 vs BM25 .81375, recall .92083 vs .88958, 18.80s build and 2.98ms warm median; registered gate passes on 80 queries/601 docs relevance-conditioned public SciFact slice. ModernBERT+BM25 highest nDCG .87815 but 148.49s build fails gate. 480 outcomes audited and six corruptions rejected; exact repeat. No full corpus claim.
- Earlier completed work: [X98](../runs/X98-dev-001/README.md) isolated four dormant bits under distractor writes. At length256 full state exact 384/384, vanilla 68/384, gated 32/384, window16 27/384; dormant-only gated 43/384 vs vanilla 83/384. Gate failed, slower and larger. Use exact verified state when semantics supplied; test ambiguous observation parsing next. [X97](../runs/X97-dev-001/README.md) compared learned tanh recurrent memory against exact registers and bounded replay. At length256 width32 scored 288/384 versus window16 230/384, exact 384/384; gate failed. Halfway reset at length256 did not change predictions, so long-stream accuracy is not long-retention evidence. Prefer explicit state for known semantics; a fresh rare-write retention test is the next meaningful recurrence question. [X96](../runs/X96-heldout-001/README.md) tested soft-label distillation on external UCI SMS normalized groups. Distillation improved exactly one clean test decision versus direct, missing its balanced-accuracy gate; both students have the same cheap size and latency. Teacher had lower false positives and higher confidence coverage. X77 pretrained-model comparison remains open. [X95](../runs/X95-dev-001/README.md) tested successor-feature policy transfer. All eight seed means improved nearest-source reuse, but GPI missed the regret gate versus shared-model replanning and degraded under dynamics drift. Prefer replanning in this small environment. [X94](../runs/X94-heldout-001/README.md) tested unseen-subject activity personalization: full residual adapter missed its gate; 48-byte bias-only correction modestly improved frozen ridge on both support constructions, exploratory only. [X93](../runs/X93-heldout-001/README.md) compared distillation and direct tiny MLP on external UCI letters: direct was better on clean inputs, distillation gate failed. X77's sparse-text versus LLM experiment remains open.
- Reinforcement learning breadth: X88 reward shaping/initialization, X89 group credit and communication, X90 temporal options, X91 constraints, X92 distributional return, and X95 goal transfer. See [RL research agenda](reinforcement-learning.md) and findings. Synthetic results are development evidence, not general RL or architecture guarantees.
- Negative results that currently constrain architecture choices: X70 0/120 ARC with zero supported candidates; X73 1/120 on a disjoint ARC slice after X72 training gains failed to transfer; X49 diffusion proposer 0/16 valid and 20.9x slower than exact scan. Details are in the scoreboard.
- Efficiency intake added candidate paper and technique records for distillation, speculative decoding, quantization beyond BitNet, adaptive/test-time compute, RAG and DSPy. X78 speculative decoding matched greedy outputs on 8/8 held-out WikiText prompts but was slower (5.602 s vs 4.072 s median) and is not accepted. X79 GGUF Q8_0 and Q4_K_M stayed within 1.05× FP16 perplexity and reduced bytes; Q8_0 was fastest on this CPU. GPTQ/AWQ/LLM.int8 remain unreproduced. X77 distillation is still planned.
- Replication audits: X84/X53, X85/X61, X86/X67 and X87/X31 replicated. X83/X18 integer counts matched, but CLINC150 publisher splits contain normalized utterance overlaps, so that audit is partial.
- No system has achieved the 20 W target. Wall-power measurement remains deferred. No secret or independently scored end-to-end agent benchmark has run.
- Offline checks: `python3 tools/validate_corpus.py`, `python3 tools/validate_resources.py`, `python3 tools/validate_prereg.py`, `python3 tools/build_findings.py --check`, `python3 tools/build_frontier.py --check`, `python3 tools/build_site.py --check`, `python3 tools/check_markdown_links.py`, and `python3 -m unittest discover -s tests -v` after `python3 -m pip install -r requirements.txt`.

## Next priorities

- Maintainer scope: text and code first across the whole lab; multimodal second. Deepen [world models](world-models.md) as a core track (six selected primary reviews, X101 planned executable observation-driven simulator); [sparse autoencoders](sparse-autoencoders.md) X100 planned rare-factor recovery with random controls.

- Maintainer addition: [embeddings research track](embeddings.md), including ModernBERT, Gemini Embedding 2 and EmbeddingGemma 2. X99 completed pinned external retrieval comparison; [report](../runs/X99-heldout-001/README.md). MiniLM+BM25 hybrid passes slice-specific gate; ModernBERT hybrid misses build-time gate. EmbeddingGemma 2 remains open. Continue IDA and memory work on separate frozen tests.

1. Apply accepted-outcome accounting to existing runs, then compare cheap exact or specialist baselines against any new model, retrieval or test-time compute candidate. Follow [efficiency and cost-effectiveness](efficiency-cost.md).
2. Keep ARC work on training-only representation changes; do not tune against X70/X73 evaluation labels. Prefer a cheaper symbolic approximation before long CompressARC-style optimization.
3. Distillation X77 remains unrun. Do not treat X78/X79 as GPTQ, AWQ, LLM.int8 or GPU speculative-decoding reproductions.
4. Continue durable memory, verification and routing work only where a new frozen test would change a decision. Cross-domain calibration remains open after X25/X26/X38.
5. Screen remaining discovery candidates only when the review would fill a named gap or change an experiment. Do not add papers merely to increase counts.

## Open decisions

- Power measurements and hardware decisions remain deferred. No spending or remote compute is approved by this file.
- The balance between continuously available 20 W operation and occasional high-power bursts still needs a measured workload definition.
- No framework selection has been made. Favor portable, small components with stable contracts until evidence supports additional infrastructure.
- Architecture, memory and autonomy claims remain hypotheses. See [roadmap](roadmap.md) and [charter](charter.md).

## Resume packet

A fresh agent should read [AGENTS.md](../AGENTS.md), select a bounded task from the priorities or an existing issue, and produce files plus evidence. Before stopping, leave changed paths/commit, experiment and technique IDs, exact verification or source references, unresolved blockers, and the next executable step. Update this checkpoint only for substantive changes; use issue/PR threads for transient coordination.
