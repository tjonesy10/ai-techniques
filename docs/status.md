# Current state and next work

Checkpoint: 2026-12-25 UTC. This is a dated handoff, not a live execution dashboard. Inspect `main`, issues/PRs and JSONL records before using it. Update this file when critical dependencies or validated conclusions change.

## Verified today

- The repository contains 12 questions, 23 papers, 23 technique records, 23 result records, 23 limitation records, 24 artifact records, 22 architecture records (19 components and three candidate compositions), 17 hypothesized relationships, nine experiment records (six planned, three development completed), two discovery records and three development runs.
- No independent held-out experiment has run. X07 has a runnable memory development harness and one recorded smoke-test run: 16/16 candidate vs 5/16 naïve baseline, 11/11 judge negative controls rejected. No broad cognitive runtime, automated ingestion, measured hardware baseline, trained model, or proven 20 W architecture exists. The offline ledger validator and harness tests passed (21 total); memory run evidence is in runs/X07-dev-001/report.json.
- X08 tested real process exits at synthetic effect boundaries: volatile replay 2/12, checkpoint-only 7/12, keyed replay and keyed checkpoint 12/12 with zero duplicate effects. Keyed checkpoint used 42 calls vs 56 for keyed replay. Six deliberate false-completion controls rejected. This demonstrates a cooperating local SQLite destination only, not general exactly-once behavior or long-duration autonomy. [Protocol](durable-proving-ground.md), [run](../runs/X08-dev-001/report.json).
- X09 extended the memory fixture to explicit target retractions. Strong chronological retrieval passed 96/128; coarse retained state and SQL reference passed 128/128, zero disagreements, zero disclosures; 11/11 invalid controls rejected. The 128 cases are eight correlated variants of 16 public templates, not independent holdout. [Protocol](retraction-proving-ground.md), [run](../runs/X09-dev-001/report.json).
- Initial 18 papers came from original arXiv sources when MCP was unavailable. Authorized alphaXiv MCP discovery, PDF query and code lookup have since been tested, with two papers added. The first recorded search returned 15 candidates; 13 remain unscreened. A focused memory/learning search returned 17 candidates and reviewed three; the new evidence changes X02 design (render-matched coarse baseline and tentative belief retention). See [discovery log](../data/discoveries.jsonl).
- No linked artifact is deemed runnable merely because it is recorded. Selected full-text reviews and abstract-only screens are distinguished. Recheck source claims before using them to justify implementation.

## Critical path

Pick the most valuable available item that is not claimed by another contributor. The entries below are recommendations for work, not claims of an assigned issue or an executing job.

| Priority | Work item | Ready when / done when |
|---|---|---|
| Done | Validate corpus and build a reusable schema/reference checker | `python3 tools/validate_corpus.py` and `python3 -m unittest discover -s tests -v` passed. Structural integrity only; source claims are not independently verified. |
| P0 | Define cognitive fixtures and an independent evaluator | X07 and X09 development suites complete; X09 adds a stronger chronological baseline and SQL cross-check. Next: independently authored held-out fixtures and X02 render-matched same-model comparisons. |
| Deferred | X01 wall-power measurement | Maintainer explicitly deferred power measurements on 2026-12-24; do not request a meter or hardware now. Preserve the whole-system target without inferring measured watts. |
| P1 | X02 memory/world-state pilot | Build exact event storage and replay verifier first. Follow [memory comparison design](memory-comparison-design.md): match render, compare retained coarse state before fine typing, and freeze belief checkpoints for transfer tests; include stale updates and deletion. Record failures and held-out effects. |
| P1 | Research ingestion expansion | Screen remaining alphaXiv candidates and use focused queries to fill high-impact gaps. Review methodology and counterevidence, pin artifacts and identify concrete architecture decisions. |
| P1 | X03/X04 independent verification and durable work | X08 crash-consistency development harness complete: checkpointing alone does not close the ambiguous commit gap; idempotent destination receipt does in this local model. Next: test changed requirements, authorization, conflicts, and destinations without reliable keyed readback; create X03 small executable creative fixtures. |
| P2 | X05/X06 modular runtime and composition search | Requires credible evaluator, measurable baseline and compatible components. Start with enumerated simple configurations, then compare budget-matched search and ablations. |

Work can proceed while hardware or access is blocked: corpus checks, protocols, fixtures, exact baselines and reviewed implementation plans are useful. Record the precise missing prerequisite instead of inventing a measurement or escalating everything to the maintainer.

## Open decisions

- Power measurements and hardware decisions explicitly deferred. No spending or remote compute has been approved by this file. Use quality, task completion and other available non-energy metrics in the meantime.
- Initial public memory development cases are defined; broader task distribution and frozen held-out set have not been built. Use the protocol, then commit a specific test plan before running it.
- No framework selection has been made. Favor portable, small components with stable contracts until evidence supports additional infrastructure.
- The balance between continuously available 20 W operation and occasional high-power bursts must be defined by measured workload and bounds, not assumed.
- Architecture, memory and autonomy claims remain hypotheses. See [roadmap](roadmap.md) and [charter](charter.md).

## Resume packet

A fresh agent should read [AGENTS.md](../AGENTS.md), select a bounded task from the table or an existing issue, and produce files plus evidence. Before stopping, leave changed paths/commit, experiment and technique IDs, exact verification or source references, unresolved blockers, and the next executable step. Update this checkpoint only for substantive changes; use issue/PR threads for transient coordination.
