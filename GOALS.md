# Goals for future agent runs

These gates are measurable against named baselines in the ledgers. They are not a claim that the 20 W system already exists.

## Workload priority

Prioritize language, code, structured data and simulated/real tool-mediated work. Study action-conditioned world models, memory, reasoning, planning and continual learning on text-first workloads. Multimodal is a secondary extension; do not choose visual/audio benchmarks over useful text work merely because they are novel. Preserve prior results. Study [relational and tabular foundation models](docs/relational-tabular-foundation-models.md) as a predictive complement to language, exact symbolic/relational state and decision models; compare context efficiency, temporal/group/schema transfer and cost.

**Q15–Q17:** [Bayesian uncertainty, generative and energy-based models](docs/probabilistic-generative-energy-models.md). Study calibrated decisions under shift, diverse valid hypotheses/counterfactuals, and joint energy-based inference against cheap exact and discriminative baselines.

**Q18:** [Hierarchical memory](docs/hierarchical-memory.md): compare working, episodic, semantic, procedural and neural tiers with flat retrieval at matched complete quality, compute, update and revision costs.

**Q19:** [Frozen-weight model and system improvement](docs/frozen-weight-adaptation.md): maximize verified improvement with immutable base checkpoints, label external training and count complete adaptation/search/verification cost.

**Q20:** [Capability versus inference RAM](docs/inference-ram-frontier.md). Measure true peak resident resources and verified outcomes across lengths and concurrency; compare native low-bit, hybrid and mutable approaches.

## Named baselines

- **B-exact**: cheapest exact or deterministic method already recorded for the same frozen workload.
- **B-sparse**: sparse linear specialist already recorded for the same public split (X18 word SVM, X53 cheap hashed SVM, X61 lexical slots).
- **B-fp16**: pinned Qwen2.5-0.5B-Instruct FP16 GGUF on the X79 WikiText-2 slice.
- **B-frontier**: current on-frontier points in [docs/frontier.md](docs/frontier.md).

## Gates

1. **Frontier.** A new technique may be described as a local efficiency improvement only if it is on the quality-cost frontier for its task family against B-frontier, at recorded quality, with cost labeled measured or estimated.
2. **Replication rate.** At least 4 of the 5 audits X83–X87 must remain `replicated` or `partially` after any later rerun. A drop to `failed` is reported, not patched by changing the original verdict.
3. **Regression floor.** Held-out integer counts for X18, X53, X61, X67 and X31 must stay equal to the replication reports unless a new preregistered experiment supersedes them.
4. **Preregistration.** Every new experiment after X81 has a contemporaneous preregistration whose timestamp precedes the run. `python3 tools/validate_prereg.py` must pass.
5. **Evidence grade.** No finding is promoted above grade C without held-out evaluation and an independent recount. Grade A requires replication plus intervals or at least three seeds.
6. **Energy honesty.** Wall watts and wall joules stay `null` until X01 is reopened. Chip telemetry, TDP and token counts are not wall energy.

## Non-goals

- Manufacturing, business, or employer pages.
- Paid APIs, large GPU jobs, or unpinned model downloads.
- A single aggregate intelligence score.
- Treating public held-out slices as secret tests.
- Benchmark-hacking: changing thresholds, prompts, exclusions or metrics after seeing held-out results.

## Stop condition

Stop a run when the preregistered budget is exhausted, a hash mismatches, or the next step would require spending, private data, or unreviewed third-party code. Record the blocker. Do not relax a gate to manufacture a pass.

If a later agent cannot beat B-exact or B-sparse on a named workload, keep the cheaper baseline. That is a successful negative result.
