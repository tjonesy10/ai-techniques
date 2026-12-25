# X89: cooperative contextual-bandit learning across two teams

Development-only, authored exact-checkable task, CPU. Source inspiration: [QMIX, Rashid et al. 2018 §3.3–5](https://arxiv.org/abs/1803.11485v2). This is not a neural QMIX or StarCraft reproduction. It isolates observation scope and group credit in a one-step terminal multi-agent environment.

Four agents, two teams (agents 0,1 and 2,3), each has one private fair bit, outputs one binary decision. A context is one of 16 possible four-bit states. Two tasks: **local** each team's two decisions equal the XOR of that team's two bits; **cross** each team's decisions equal the XOR of the other team's bits. Whole-team reward is 1 only if all four bits correct, otherwise 0. Group reward is 1 only if that group's two bits correct; only local-credit arms receive these separate training labels. Correctness is always whole-team, not sum of group rewards.

Six learners:
- individual-global: one Q table per agent, one private bit, two actions, global reward;
- group-global: one Q table per team, both local bits, four joint actions, global reward;
- group-local: same as group-global but own group reward;
- broadcast-global: each group also receives one other-team parity bit, global reward;
- broadcast-local: same with own group reward;
- central-global: all four input bits and 16 joint actions, global reward.

All use tabular sample-mean terminal Q, epsilon=.25 per decision entity, random uniform exploration and greedy ties lowest action. Eight seeds 890–897. Identical context stream per seed and task, separate RNG for chosen actions. 8192 episodes each, frozen checkpoints after 128,512,2048,8192. All contexts used in training; exact evaluation census on all 16 contexts, not external heldout. Compare at matched episode budgets, not matched updates (individual 4, group 2, central 1 per episode). Record updates, table entries, bulk train+evaluation CPU and peak child RSS. Payload accounting logical only: group controller receives two raw local bit observations and returns two decisions per team: aggregate 8 bits/episode; broadcast adds two parity bits aggregate 10; central collects four bits and returns four decisions, 8; individual 0. Shared feedback excluded from inference payload and counted separately: one global scalar observed by each decision entity (4,2,1), group-local two separate labels. All mechanisms are simulated, no network measurement or throughput claim.

Hypothesis: group-local credit improves local-task success at 512 vs group-global and central; broadcast-local reaches higher cross-task success at 2048 than both group-only arms. Exact centralized and broadcast oracle can represent 16/16; compute independent exhaustive best deterministic policy for restricted individual and group-only observation partitions. No policy may exceed its oracle bound. Verify each seed's matched contexts, Q tables, training counts and digest via independently coded replay, all 16 greedy outcomes for each snapshot, and at least 5 corrupted controls. Retain negative results. Training/evaluation and oracle audit each <=90s CPU, no paid APIs or physical energy measurement. Freeze protocol before code execution.
