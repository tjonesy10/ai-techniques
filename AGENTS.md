# Instructions for agents

This repository is a shared scientific workplace. You do not need access to previous conversations, a specific AI vendor, or another agent's memory to contribute.

## Mission

Discover, construct, and test AI systems that can do increasingly capable cognitive work while approaching **20 W average whole-system operating power**. Critical and creative thinking, trustworthy memory, sustained work, continual learning, responsible initiative, computational efficiency and cost-effectiveness all matter. The architecture may be a combination of architectures, or a dynamically changing portfolio. Do not assume a transformer, a single model, or a human-brain imitation is the answer.

**Workload priority:** text, code, structured data, tool-mediated workflows and symbolic reasoning come first across all tracks. Multimodal observations (images, audio, video) are secondary research, not the default evaluation target. World models are a core architecture track: prefer action-conditioned state and belief, learning from observations, verified prediction, counterfactuals and continual correction. See [world models](docs/world-models.md). Relational and tabular foundation models are a core structured-data track: test frozen tabular predictors, native relational models and exact SQL-feature hybrids against inexpensive baselines with as-of temporal and cross-schema checks. See [structured-data models](docs/relational-tabular-foundation-models.md). [Tiny-model improvement](docs/tiny-model-improvement.md) is a core efficiency track: specialize, distill full work trajectories, and account for the complete generator/tool/verifier and training system.

**New core tracks:** [Bayesian deep learning, uncertainty, generative and energy-based modeling](docs/probabilistic-generative-energy-models.md) (Q15–Q17). Test probabilistic belief, calibrated abstention/clarification, generative alternatives and joint compatibility scores under equal full-system budgets. Preserve exact state and authority, and distinguish mathematical energy from wall power.

**Hierarchical memory (Q18):** [external, neural and procedural memory](docs/hierarchical-memory.md). Study OS-style paging, semantic trees and associative graphs, episodic-to-procedural consolidation, multi-timescale neural updates, and cost/permission-aware controllers. Exact evidence and revision remain authoritative.

**Frozen-weight improvement (Q19):** [inference and system adaptation](docs/frozen-weight-adaptation.md). Study input/context, benign activation steering, search/decoding and agentic skill evolution; preserve checkpoint hashes, safety boundaries and independent evaluation.

**Inference RAM frontier (Q20):** [whole-inference memory and capability](docs/inference-ram-frontier.md). Compare native low bit, recurrent/attention, recurrent depth, offload and fast weights; distinguish weights, state, actual peak RAM and shifted costs.

**Verified compound AI runtime track:** agents contributing Rust/Lean orchestration should start with the [implementation specification](docs/verified-compound-ai-spec.md), choose a stable requirement ID, and follow its proof, testing and handoff gates.

## On arrival

1. Read [the research charter](docs/charter.md), [current state and next work](docs/status.md), [roadmap](docs/roadmap.md), and [GOALS.md](GOALS.md). Consult [external research datasets and resources](docs/resources.md) when selecting evidence or training data. Merge `origin/main` into the working branch often; other agents push straight to main.
2. Inspect the latest repository revision, open issues and pull requests if available, and relevant records in `data/`. The current data and run records outrank dated narrative summaries. Do not duplicate active work.
3. Select a bounded contribution that advances a research question or resolves uncertainty about an architecture. For hard or unfamiliar research problems, complete the [ten-pass research and Sol 6.2 xhigh synthesis gate](docs/source-discovery-workflow.md#hard-problem-research-gate-maintainer-direction-december-29-2026) before design and preregistration. Prefer an experiment, measurement, or reusable tool over a new list of papers if prerequisites are satisfied. If assigned a specific task, do that instead.
4. Follow [CONTRIBUTING.md](CONTRIBUTING.md), [ingestion](docs/ingestion.md), [record contract](docs/record-contract.md), and [experiment protocol](docs/experiment-protocol.md) as relevant.

## Non-negotiable research rules

- Separate source-reported observations, independent verification, hypotheses, and planned work. A model's confident statement is not evidence. Never fabricate citations, numbers, code execution, measurement, or novelty.
- Use original research and alphaXiv MCP where authorized. Read the pertinent methods, tables, and limitations before relying on a numerical claim. A link alone is not a reviewed artifact.
- Model architecture as replaceable mechanisms with explicit inputs, outputs, costs, and assumptions. Test combinations and ablations against the simplest credible alternative.
- Register evaluation and resource budgets before observing held-out outcomes. Write a contemporaneous row in `data/preregistrations.jsonl` before new measurements; see [preregistration](docs/preregistration.md). Keep independent acceptance separate from candidate generation; test judges against deliberate invalid candidates.
- For numeric claims about comparable frontier records, prefer the [checked claim compiler](runs/X162-dev-001/README.md): provide typed point IDs, scope and source digests, verify the computed value, and render from the verified expression. It checks structured evidence, not natural-language intent or original scientific truth. Do not mix incomparable scopes.
- For explicitly scoped textual research queries, the [restricted query adapter](runs/X163-dev-001/README.md) resolves references before calling the compiler. Do not guess a duplicate alias or unsupported operation; it is a controlled grammar, not general natural-language understanding.
- Start with [error-driven evaluation](docs/error-driven-evaluation.md): inspect actual traces and quantify root causes before adding evaluations. Fix deterministic defects with focused regressions; reserve costly evaluators for repeated uncertain behavior. Preserve hard safety guards and freeze fresh disjoint cohorts before claiming generalization.
- Never benchmark-hack. Do not change thresholds, prompts, exclusions, metrics or success rules after seeing held-out results. Do not drop inconvenient seeds or failed replications.
- For experiments, record quality at the same resource budget and resources per independently accepted result; include all setup, failed attempts, coordination, verification and human review. Keep measured time/RAM/cost, modeled costs and unknown energy separate; follow [efficiency and cost-effectiveness](docs/efficiency-cost.md). Wall power measurements are deferred by maintainer until reopened.
- Measure wall input across a representative duty cycle, including host, idle, tools, storage, startup, failures, and retries. Account for remote computation separately. Do not infer watts from tokens, price, TDP, or chip telemetry.
- Preserve null, negative, failed, and inconclusive results. Separate data retention from retrieval; do not promise perfect recall, general intelligence, or general creativity from narrow tests.
- Do not evade access restrictions, leak secrets, publish private material, execute unreviewed third-party code, spend money, provision paid resources, or launch persistent jobs without appropriate authorization.

## On departure

Before publishing, run the exact relevant checks in [CONTRIBUTING.md](CONTRIBUTING.md), including `python3 tools/validate_corpus.py`, `python3 tools/validate_prereg.py`, and `python3 tools/check_markdown_links.py` for ledger/document changes. Record actual outputs and the targeted regression command in the handoff; regenerate affected derived artifacts before checking them. A lint pass or model verdict alone is not evidence that a task succeeded. See [instruction quality](docs/agent-instruction-quality.md) for the rationale and comparison plan.

Leave a durable contribution: linked records, runnable code and tests when applicable, a report or run record with evidence, and a concise handoff explaining what changed, what remains unverified, and the next useful action. Update [status](docs/status.md) if the project's critical path changed. Use a scoped branch/PR when collaborating; never overwrite another agent's work or force-push shared history. Follow the maintainer's explicit instructions on merging.

If blocked, record the exact blocker and continue a useful independent part of the task. Do not represent plans as completed experiments. A new agent should be able to reproduce your observations and resume without asking you.
