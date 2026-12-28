# Instruction quality: measurable compliance, not just polished prompts

Maintainer-supplied [Reporails Q3 report](https://reporails.com/articles/state-of-ai-instruction-quality-q3-2026), Gábor Mészáros, October 13, 2026. [Pinned companion data/methodology](https://github.com/reporails/reports/tree/14d9b8491f8549cc5247cbb7fb6d2f86453f9462/2026-Q3), CC-BY-4.0 declared. Reviewed December 28, 2026 UTC.

## Evidence

- 10,000 public English-language GitHub repositories selected by stars; 9,784 mapped setups, 9,776 with diagnostics at repository level. The published aggregates identify 8,910 with at least one specificity finding (91.14%); 655,791 findings among 1,894,268 directives/constraints (34.62%). Those are lint results, not observed agent errors.
- 19.6% of 2,816 scored sub-agent files fell below 5 on the publisher's composite metric versus 6.8% of 25,095 main files. Stars had little relationship to score (Spearman rho −0.028, n=9,674). Hook prevalence: 746/9,784 (7.62%); absence of an agent hook does not establish absence of external enforcement.
- Independently downloaded the two pinned files, parsed the 10,000 rows, counted 9,784 with at least one detected agent setup and 4,213 with more than one (43.06%). Recomputed headline fractions using the published aggregate counts. No original instruction corpus or per-file scores are published and no CLI execution was performed. [Scoring guide](https://reporails.com/docs/score-guide).
- SHA-256 of `repos.jsonl`: `cfe112aa45c99817f308337b88e178796e596e9b99d5afcdacb43f0eb9f6d13e`; `stats_public.json`: `97a69659e5ff94c21a1b7a910e79aa10a03aa5aa4f9e234f76510e844b2e9ccf`.
- Caveats: self-designed diagnostic (CLI parser 0.6.1, scorer 0.6.2); excludes large configurations and unscorable setups, samples public popular English repos, not code or linked docs outside default loading rules. Do not treat higher lint score as a causal improvement in task success or compare Q2/Q3 scores directly. The companion metadata lacks individual instruction text and scores; this does not support training a labeled per-file quality predictor.

## Operational design for any agent

Keep root instructions brief and link one canonical contract for each rule. Split guidance by applicability, not arbitrary length. Put critical constraints into enforced interfaces rather than repeating them in many files. Task handoffs should carry:

| Required field | Example in this repository |
|---|---|
| Outcome and acceptance | Implement a named requirement from [runtime spec](verified-compound-ai-spec.md); prove it with a frozen independent positive/negative oracle |
| Scope and ownership | Immutable base revision, exact paths, allowed effects, current authority, conflicting work to avoid |
| Preconditions | Research question, prior run, fixture hash, pinned dependencies; check current status |
| Executable check | `python3 tools/validate_corpus.py`, `python3 tools/validate_prereg.py`, targeted test command in the run record |
| Failure behavior | Record failed gates unchanged; hold uncertain effects, do not claim success or enlarge scope |
| Receipt and handoff | Commit ID, actual command results, scoped limitations, unverified assumptions, next independent task |

Soft goals such as “be creative” should remain goals, not language falsely suggesting an enforceable invariant. Hard gates require explicit tests, independent observations and, where appropriate, a small formally specified runtime. A hook can enforce only the paths it mediates. Audit hooks and gates with deliberate violations as well as valid work.

## Proposed comparative evaluation

On frozen synthetic code tasks compare generic persona/rules, precise file/command and completion guidance, and the same guidance with a deterministic admission/effect/acceptance gate. Keep models, tasks and time/token allowance matched; use fresh cases and blinded independent test oracle. Include missing command, conflicting policy, wrong scope, stale revision, fake success, malicious tool text, omitted review and valid exceptions. Measure completed useful tasks, forbidden accepted actions, missed legitimate tasks, model calls, actual compute/time and review effort. Score structural lint separately; do not optimize for the linter alone. Use no proprietary instructions or real credentials. Compare with [OpenFactory](openfactory-review.md) and [workspace/context coherence](workspace-context-coherence.md); keep M2–M4 as the current critical path.
