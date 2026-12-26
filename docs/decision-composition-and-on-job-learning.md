# Decision reading, composition, and on-the-job learning

Three primary preprints reviewed through alphaXiv on 2026-12-26; all results below are author-reported and unreplicated here. No paid compute or power measurement.

## Loop, ask, or think

[Loop or Ask? Where Decision Models Should Spend Extra Compute](https://arxiv.org/abs/2612.40766v1), Peize Ding, Dec 22. Compare SanSi latent loops, task-family decomposition into fact lookups composed externally, and Qwen3-1.7B generation. Table 2 (three seeds, each condition its own budget):

| Decision | Loop 1 | Loop 8 | Ask 8 | Think 1024 tokens |
|---|---:|---:|---:|---:|
| Rules | 47.7 | 68.2 | 99.2 | 88.2 |
| Chains | 51.9 | 65.6 | 84.3 | 95.6 |
| FrozenLake 4x4 | 26.1 | 18.5 | 91.7 | 32.2 |
| FrozenLake 8x8 | 32.1 | 25.3 | 61.1 | 28.7 |
| ALFWorld single decisions | 51.5 | 69.7 | 73.7 | 79.3 |

At nearest matched compute, paper reports 94% ask vs 70% direct on rules. For containment chains, serial thinking took roughly 30 seconds/decision, vs 1–5 seconds for loop/ask in its laptop measurements. Confidence-based loop/ask routing did not improve over random mixing. The tasks use templated semantics and hand-composed solvers; an exact parser could solve them without inference. ALFWorld measures individual choices, not complete episodes. No code indexed by alphaXiv.

**Lab consequence:** don't treat model loops, thinking and exact composition as interchangeable. Track errors separately: missing/wrong facts, known-correct facts combined incorrectly, incomplete candidate generation, and validated executed outcome. Run the exact parser as a cost floor.

## Learning on the job

[How Much Can Small Language Models Learn on the Job?](https://arxiv.org/abs/2612.28037v1), Sirisilp Kongsilp, Dec 17. Six model families/sizes (0.8B–1.7B nominal) with 1,200 practice tasks per learning run and an oracle judge. Self-written notes made no significant improvement and often produced vague repeated instructions. Expert LoRA achieved up to 56-point improvement on practice-like held-out tasks but shrank sharply on BFCL. BFCL multi-turn base teacher changes: Llama3.2-1B +10.3 points, Gemma-3-1B +11.0, Falcon3-1B +3; Qwen3-1.7B -4.3 vs own-success LoRA +3.0. Expert training can increase irrelevant tool calls and damage reasoning. Adapter updates every 10 tasks took 1–16 minutes on A100; 70–98% of task time spent training. Retrieval memory 1.26 MB after 1,200. Not on-device performance.

The paper points to [code, fixed splits, tasks, and per-question results](https://github.com/kratai-desci/research/tree/learning-potential) (MIT code, CC BY 4.0 data as stated; branch not independently downloaded here). AlphaXiv has no indexed implementation. Prefer reusing the task fixtures after inspecting source/license, and separate benchmark transfer, invalid-call abstention and learning cost. Do not compare only practice gains.

## Shared small-agent decision controllers

[Seer](https://arxiv.org/abs/2611.26423v1), Yuhao Zhou et al., Nov 19. Separately trained 9B-based simulator and value estimator guide frozen Qwen/Gemma agents via imagined next-action search; only selected action is executed and only actual result enters citable history. GAIA Qwen3.5-4B base 13.6%, width 4 29.1%, width 32 41.7%; Qwen3.5-9B 22.3%, 35.9%, 50.5%. Width 32 below best tested in 14/40 task-model settings. Two guides use 0.7M call-response pairs and 1M value training samples. Shared visit extraction service is a Qwen3.5-397B-A17B, so results do not establish pure local deployment, let alone 20 W. Four trajectories and depth-one imagined search are not matched compute. No indexed implementation; compare exact known simulation, direct scoring, and real execution at equal budget.

**Lab hypothesis:** a lightweight, versioned symbolic prediction for familiar state transitions can provide some of Seer's planning benefit with no learned simulator; for uncertain outcomes use bounded verification or abstention, never treat imagined content as evidence. Evaluate on a new domain with independent oracle and exposure to wrong world models. Link candidate coverage to total CPU per correct accepted outcome, not tool call count alone.

The first next experiment should use a new text task with known simple facts and compositional constraints. Freeze model-independent candidate construction, direct and decomposed prompts, exact parser and source oracle, and report actual Dory/Inkling cost including all lookups. Avoid reusing a previously scored slice for an adoption claim.
