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

## System Prompt Index and AISPA

Maintainer-supplied [System Prompt Index](https://systempromptindex.ai/), reviewed December 28, 2026 UTC. The [gallery](https://systempromptindex.ai/gallery) displays 1,058 audited prompts across 418 products, of which 94 are human-reviewed and 964 machine-audited; it reports 596 violations. The count is of annotations, not 596 distinct unsafe products or demonstrated incidents. The collection is mutable and includes third-party extracted prompts; provenance, authenticity, completeness, redistribution rights and deployment status vary. Do not copy such prompts into the repository or submit confidential prompts to the site's audit form.

The authors' [AISPA v2 paper](https://arxiv.org/abs/2607.28617v2), August 6, 2026, examines 3,249 instructions across 88 commercial products using eight user-protection dimensions. Author-reported results: roughly 40% of products contained at least one problematic directive, 98.9% contained at least one protective directive, and only 24% addressed all eight dimensions. This original sample is distinct from the larger current gallery. The dimensions cover identity transparency, factual integrity, privacy, tool/action safety, user agency, unsafe requests, harm prevention and fairness. Abstract and gallery metadata reviewed; original annotations, method reliability and inference outcomes not independently reproduced.

**Application:** adopt these eight categories as a requirements-review lens beside Reporails structural lint. Construct original synthetic instructions and use independently licensed, intentionally published examples only after source/license review. Test both protective rules and contradictory instructions with paired, fresh scenarios, and report actual task outcomes and independent enforcement separately from text audit labels. Include valid authorized actions so a gate cannot win simply by refusing everything. For the Rust/Lean runtime, compile hard constraints (scope, tool authority, revision, cost, acceptance) into executable policies; leave soft guidance in the prompt and measure behavior. Keep the instruction hierarchy and evidence origins explicit. No proprietary prompt content, account data, or private instructions belong in the corpus.

See [Agent-assisted maintenance and evaluation loop](agent-maintenance-eval-loop.md): convert reproducible failures into independent regression fixtures, not more generic prose rules.

## Durable decision records

[Rulings](rulings-decision-ledger.md) is a useful minimal human decision-record interface. Preserve raw source, typed applicability and current revision separately; enforce the existing authority gates instead of turning search similarity or one-off approvals into durable permission.
