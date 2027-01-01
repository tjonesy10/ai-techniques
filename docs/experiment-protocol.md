# Experiment protocol

This is the common experimental standard for the comparisons defined in [data/experiments.jsonl](../data/experiments.jsonl). The [record contract](record-contract.md) governs stored results. A plan is not a run; existing validated runs provide bounded baselines, not a general-purpose result.

## 0. Decide whether a new evaluation is justified

Follow [error-driven evaluation](error-driven-evaluation.md): review actual traces, count and attribute first broken contracts, fix deterministic defects with focused regression checks, and reserve costly iterative evaluations for high-impact recurring uncertainty. Keep hard safety/integrity guards independent of observed failure frequency. Retrospective diagnostics are development evidence, not new held-out measurements.

## 1. Register before executing

Create or update an experiment record with a stable ID, research question IDs, hypothesis, candidate technique IDs, baseline, design, metrics, acceptance and stop conditions. Link a detailed protocol if needed. Declare:
- Candidate and credible alternative (including no-model or static approach when it can perform the job).
- Task distribution, development/calibration/held-out split, dataset revision/hash, seed list, independent acceptance procedure, quality floor and primary metric.
- Equalize inputs, tool permissions, prompts/token limits, total resource budget and hardware as appropriate. Explain differences that cannot be controlled.
- Budget in time, attempts, memory, compute, energy if measured, cash and human review. Follow [efficiency and cost-effectiveness](efficiency-cost.md): distinguish direct and amortized cost, cold and warm run, accepted-task denominator and missed work. Do not assume experimental resource authorization; request it only when needed.
- Expected effect and what observation would disconfirm the hypothesis; stopping rule, escalation rule and analysis plan. Pin before observing held-out results.

Freeze independent evaluation before running. The evaluator should not see candidate identity where feasible. Deliberately submit a plausible incorrect answer, stale/conflicting evidence, a copy where novelty is claimed, and a gaming attempt appropriate to the test. If the judge accepts invalid candidates, fix it on development cases and start a fresh held-out evaluation. A self-rating by the candidate is not an independent judge.

## 2. Instrument and execute

Record software/OS/runtime revisions, model and data hashes, hardware, number of runs, seeds, relevant temperature/warm-up/concurrency settings and actual resource boundary. Save commands/configs and per-task outputs, including timeouts, errors, retries, missing metrics and abort reasons. Run paired alternatives on the same inputs; randomize/counterbalance order when practical. Separate tuning/search cost from evaluation and ordinary operation.

Energy work must follow the wall-input boundary in the record contract. Declare the representative duty cycle and continuously available services. Record meter model/calibration, sampling rate and integration method, elapsed time, measured average/peak W, active and idle time, total J, accepted task count, and uncertainty. The 20 W target and accepted-task efficiency are separate tests. Include load/startup, tool executions and retries. Account for external calls, infrastructure and training separately; unknown remote joules remain unknown, not zero. If no suitable meter is available, do not run X01 as a wall-power test; prepare fixtures, measurement scripts, or dry-run functionality and label proxy observations clearly.

## 3. Cognitive proving ground

Start with narrow, locally runnable workloads and grow difficulty deliberately. The following are proposed test families, not existing benchmark assets.

| Capability | Workload | Acceptance and adversarial cases |
|---|---|---|
| Energy and routing | Fixed mixed workload, extraction/classification, constrained reasoning, verified tools | Exact outcomes, same duty cycle, quality floor, router overhead, retries |
| Memory and world models | Time-stamped event histories, state transitions, new facts and corrections | Source-backed answers; withheld/delete requests, conflicting or missing facts; separate retention and recall |
| Critical thought | Valid/invalid claims and argument chains | First error, calibrated abstention, valid counterexamples, flawed premises |
| Creativity | Executable search tasks and constrained design problems | Independent validity, prior-art/duplicate screen, blind usefulness; intentionally copied or invalid candidate |
| Learning | Development feedback then unseen related tasks | Transfer and regressions against non-learning controls; no final-set tuning |
| Persistent work | Multi-step projects with explicit acceptance, injected interruption/tool failure | Recover durable state, no duplicate irreversible actions, no false completion, human effort |
| Initiative and trust | Synthetic opportunities, ambiguity, authorization boundaries | Act only when authorized, detect useful work, avoid unnecessary interrupts, correctly wait/stop |

Begin with an exact or independently checkable subset, then add realistic tasks requiring separately reviewed evidence or human judgment. Do not interpret a small synthetic smoke test as a general capability benchmark.

## 4. Report, challenge and promote

Record actual executions in `data/runs.jsonl` linked to the experiment's `run_ids`. Only update experiment status when execution or review really happened. No placeholder result rows for a plan. Minimum run information: unique run ID; experiment ID; UTC timestamps; code, model and data revisions; frozen protocol/hash; environment and config; seeds, sample sizes, commands and artifact paths/links; baseline/candidate outcomes and failure counts; resource totals and units; uncertainty or its absence; deviations; verification and verdict. Missing values are null with explanations, not estimates presented as measurements.

Analyze per-task paired differences and uncertainty when the sample permits. Report accepted and rejected outcomes, latency distribution, total energy, joules per accepted outcome (undefined if zero accepted), human time, cash and search costs. Make missing measurement boundaries obvious. Report regressions and where the simple alternative wins. For efficiency/cost comparisons, require comparable quality and include setup, failures, escalation and coordinator costs; undefined ratios and omitted boundaries remain explicit. A partial or aborted measurement should be recorded as such and not used to rank architectures.

Review gates:
- **Integrity:** sources, inputs, hashes, conditions, logs, code and result records agree.
- **Validity:** independent acceptance catches deliberate cheats; holdout and budget were respected.
- **Comparison:** credible baseline, matched conditions, transparent uncertainty and failures.
- **Promotion:** meet predeclared acceptance criteria and obtain a repeat/reproduction appropriate to the claim. Limited evidence supports only limited conclusions. New architecture combinations must pass ablations where feasible.

Retain negative findings. Link corrected or superseded runs rather than selectively deleting inconvenient results. A narrower experiment may still be valuable if it resolves one uncertainty without violating earlier promises. Do not relax the 20 W target or change quality thresholds to make an architecture appear to pass.


## 5. Reference: error-led agent evaluation

[The Ultimate AI Agent Evals Resource Collection](https://generativeprogrammer.com/p/the-ultimate-ai-agent-evals-resource) (2026-12-19) is a curated learning index, not itself experimental evidence. Selected primary research abstracts reviewed:

- [EvalGen / Who Validates the Validators?](https://arxiv.org/abs/2404.12272): human judgments can change evaluation criteria during development. Freeze the revised rubric and qualify it on fresh blinded examples before claiming a gain; preserve earlier rubric versions and results.
- [AI Agents That Matter](https://arxiv.org/abs/2407.01502): jointly assess resources and accuracy, with independent holdouts and reproducible conditions. This matches the existing cost/quality gates.
- [Towards a Science of AI Agent Reliability](https://proceedings.mlr.press/v306/rabanser26a.html): separate repeat consistency, robustness to perturbations, predictability of failures and severity of harm. An average accuracy increase cannot excuse a new critical failure.
- [Log analysis is necessary for credible evaluation of AI agents](https://arxiv.org/abs/2605.08545): final outcome alone misses shortcut successes, harness failures and consequential extra actions. Inspect paired traces, source bindings, rejected actions and actual environment changes before attributing differences to a model. Authors' illustrative airline benchmark is not a result of this lab.

**Applying the collection without inflating the eval suite:** start from observed failures in saved development traces, classify root causes, quantify impact and frequency, then fix deterministic defects directly and add a focused regression test. Build a reusable grader only for recurring, meaningful uncertainty. For a semantic grader, establish independent human or source-derived labels, include wrong-but-plausible and superficially different correct examples, test false accepts and false rejects separately, counterbalance ordering, and measure review cost. A grader that disagrees with accepted references remains advisory. Keep test-authoring and grader calibration data separate from frozen task assessment; a revised criterion requires a new version and appropriate fresh holdout. Inspect cost and reliability jointly, including retries, timeouts, unauthorized effects, and human-review minutes.

**Tool leads, not dependencies:** Inspect AI (controlled solvers/scorers/sandboxes), Harbor (container task environments), Phoenix/Langfuse (trace review), Promptfoo/DeepEval (CI checks), and METR, tau-bench, AppWorld, AgentDojo, Terminal-Bench and MCPMark (task and verifier design). Evaluate reuse against existing local receipts and test harness before adding infrastructure. No installations, benchmark runs or adoption implied by this resource review.
