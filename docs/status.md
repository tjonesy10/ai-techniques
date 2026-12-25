# Current state and next work

Checkpoint: 2026-12-25 UTC. This is a dated handoff, not a live execution dashboard. Inspect `main`, issues/PRs and JSONL records before using it. Update this file when critical dependencies or validated conclusions change.

Historical reverse-chronological notes were moved verbatim to [status-log.md](status-log.md). Current counts come from the ledgers and the generated [findings scoreboard](findings.md).

## Current state

- Ledger counts: run `python3 tools/build_findings.py --summary` or read [findings.md](findings.md). Do not copy older narrative counts forward.
- Latest completed work on `main`: [X82](../runs/X82-dev-001/README.md), sequential arithmetic policy gradient compared to supervised exact teacher and deterministic enumeration. Supervised beam8 52.93%/46.09% versus REINFORCE 19.73%/32.42% and learned baseline 18.75%/34.38%; exact scan 100% and faster on small retrospective timing. 11,008 independent checks, 7 corrupt controls, finite-difference gradient and byte-identical refit. Next consider shaping/verification budgets and freeze separate RNGs; avoid tuning current generated tasks.
- [X81](../runs/X81-heldout-001/README.md), fixed-quota contextual bandit on new digits workload. Adaptive training reward increased at matched 225/450 rich quota but heldout routes tie simple margin in all four conditions; registered improvement gate failed. 14,400 logged chosen rewards, 112 policies, seven controls and byte-identical refit verified. Prefer margin; diversify RL families without tuning this test.
- X80 retrospective contextual-bandit off-policy evaluation on X55 receipts. Doubly robust estimation reduced RMSE versus IPS under positive support; a direct model was best for one target; zero overlap required abstention. Not a new holdout or authorization result. See [X80](../runs/X80-dev-001/README.md). X76 and X75 remain the latest authored RL MDP comparisons.
- Negative results that currently constrain architecture choices: X70 0/120 ARC with zero supported candidates; X73 1/120 on a disjoint ARC slice after X72 training gains failed to transfer; X49 diffusion proposer 0/16 valid and 20.9x slower than exact scan. Details are in the scoreboard.
- Efficiency intake added candidate paper and technique records for distillation, speculative decoding, quantization beyond BitNet, adaptive/test-time compute, RAG and DSPy. Those records have no local evidence. Planned follow-ups: X77, X78, X79.
- No system has achieved the 20 W target. Wall-power measurement remains deferred. No secret or independently scored end-to-end agent benchmark has run.
- Offline checks: `python3 tools/validate_corpus.py`, `python3 tools/validate_resources.py`, `python3 tools/build_findings.py --check`, `python3 tools/check_markdown_links.py`, and `python3 -m unittest discover -s tests -v` after `python3 -m pip install -r requirements.txt`.

## Next priorities

1. Apply accepted-outcome accounting to existing runs, then compare cheap exact or specialist baselines against any new model, retrieval or test-time compute candidate. Follow [efficiency and cost-effectiveness](efficiency-cost.md).
2. Keep ARC work on training-only representation changes; do not tune against X70/X73 evaluation labels. Prefer a cheaper symbolic approximation before long CompressARC-style optimization.
3. If local checkpoints are already pinned, run planned X78 speculative decoding or X79 quantization only as frozen comparisons against the same model without the optimization.
4. Continue durable memory, verification and routing work only where a new frozen test would change a decision. Cross-domain calibration remains open after X25/X26/X38.
5. Screen remaining discovery candidates only when the review would fill a named gap or change an experiment. Do not add papers merely to increase counts.

## Open decisions

- Power measurements and hardware decisions remain deferred. No spending or remote compute is approved by this file.
- The balance between continuously available 20 W operation and occasional high-power bursts still needs a measured workload definition.
- No framework selection has been made. Favor portable, small components with stable contracts until evidence supports additional infrastructure.
- Architecture, memory and autonomy claims remain hypotheses. See [roadmap](roadmap.md) and [charter](charter.md).

## Resume packet

A fresh agent should read [AGENTS.md](../AGENTS.md), select a bounded task from the priorities or an existing issue, and produce files plus evidence. Before stopping, leave changed paths/commit, experiment and technique IDs, exact verification or source references, unresolved blockers, and the next executable step. Update this checkpoint only for substantive changes; use issue/PR threads for transient coordination.
