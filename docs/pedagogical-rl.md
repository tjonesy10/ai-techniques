# Pedagogical reinforcement learning: teach reachable solutions

Reviewed the [December 21 author thread](https://threadreaderapp.com/thread/2135073982063808520.html) and its linked [25-page paper by Chakraborty et al.](https://oasys-lab.org/papers/pedagogical-rl.pdf), particularly §2–3 and Appendices A–C. This is the expanded December 2026 report, not the preliminary May essay. No arXiv identifier confirmed or local training performed.

## Mechanism

A correct solution is not necessarily learnable by a weak model. A copy of the student acts as a teacher with access to the training target or reference feedback. Only its demonstration, not its private answer-conditioned planning, is imitated. Teacher training seeks successful demonstrations that the unprivileged student can plausibly produce. This differs from sampling failed student rollouts and correcting their tokens afterward.

Two complementary reachability estimates are useful: compare each demonstrated token's student log-probability to the most probable alternative; compare its probability with versus without target information. A smooth maximum penalizes isolated hard jumps; a highest-gap window detects implicit answer leakage. Multiply task reward with reachability rather than allowing a high score on one failed dimension to compensate for the other. Student imitation may downweight exceptionally surprising tokens. These scores are heuristics for teachability, not a guarantee of sound inference.

## Author-reported evidence

| Setting | Comparison | Result |
|---|---|---|
| Qwen3-4B-Thinking-2507 competition math, Table 2a, pass@4, 16K-token cap | Original / GRPO / OPSD / privileged SFT / PRL | 34.2 / 39.4 / 40.7 / 43.9 / 57.8% mean across four tests. Heuristic leak: ordinary privileged SFT 60%, PRL 3%. |
| Qwen3-4B BrowseComp-Plus, Table 2b, 150 held-out questions | RL-only vs teacher imitation then RL | Gold-document recall 8.3 vs 25.2%; not answer accuracy. Before final RL, early-answer rate 56% without vs 4.2% with pedagogical thinking; an additional early-answer penalty confounds the ablation. |
| Qwen3-4B-Instruct-2507, Table 3 | GRPO vs PRL | Hard APPS pass@8 13→28%; hard LiveCodeBench 17→22%. |
| Tabular four-key maze, Table 4, eight runs, fixed learning rate | Product with spike-aware reward vs additive, mean-gap or correctness only | 96.2% student success versus 0% for each ablation. Tuned product 98.3%; sharing teacher knowledge across gate states permits mean-gap method to reach 96.9%. |

Rollout budgets include teacher training, demonstrations and student RL, but not necessarily equal generated tokens, teacher scoring passes, search costs or training FLOPs. Appendix C uses H100 GPUs; teacher and student training and task-specific schedules matter. The leak metric is textual pattern matching, not proof that answers were derived correctly. Training-curve BrowseComp checkpoints use a subset of training prompts; only Table 2b is held-out. The maze gives special teacher shortcuts; it is a useful failure construction, not a universal RL result.

## Near-term experiment proposal

Start with our existing symbolic world models and small-model test harness, not a paid GPU job.

- Build fresh benign multistep rule, graph, or arithmetic tasks with an independent exact verifier. Generate solution traces both with legal evidence-dependent steps and with answer-conditioned leaps. Teacher privilege is confined to training; student inputs must not contain hidden labels.
- Cheap precursor: compare correctness-only, additive and conjunctive selection, mean vs spike-aware reachability, and an exact state/action eligibility gate on the same fixed candidate pool. Include padding, a single unsupported critical step, alternative valid paths, and guesses that happen to match the answer. Independently score path validity and answer consistency. An exact available verifier is a strong comparator; the reachability heuristic may add no value.
- Then evaluate whether selected demonstrations improve fresh rule families and longer tasks for the same frozen small-model context budget or a tiny supervised policy. Both learner and teacher costs count. Do not label this full neural PRL; Dory/Inkling LoRA is a separate future experiment requiring feasible hardware.
- Compare with ordinary valid imitation, exact solver-generated examples, on-policy sampling, and the bottleneck upsampling approach in [Frontier SFT](frontier-sft.md). Teacher confidence, student plausibility, and logical correctness must remain independent. Preregister before scoring, require no increase in unsupported actions, track coverage, held-out success and full cost per independently accepted outcome.

The broader connection to [reasoning-memory separation](reasoning-versus-memorization.md) is that a transferable procedure may be more valuable than a memorized final answer. A teacher should supply evidence-grounded steps rather than force the learner to acquire a shortcut.
