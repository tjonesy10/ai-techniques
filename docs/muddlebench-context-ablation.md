# X288: clarification with matched ambiguity and missing information

MuddleBench (arXiv:2612.05041v1, Dec 3 2026) separates recoverable
surface ambiguity from missing decision-critical information. The authors'
simulated GECOR restaurant subset has 9 matched quadruples, 36 public turns,
each with CC/AC complete (ACT) and CI/AI incomplete (ASK). This is not the
main paper test split, a tool execution or a real reservation. Source:
[dataset](https://huggingface.co/datasets/McmanusChen/MuddleBench/tree/f53ba57da979804858da42e600c3788646dc4d06/full_5383/route_1/gecor).
The dataset card identifies mixed upstream licenses; do not redistribute
source dialogue or oracle fields. Pin public and evaluator file hashes.
The publicly released file named oracle_private is read only for group,
cell and reference decision, never rendered into prompts.

Select two quads with two dialogue-prefix turns and two with four turns,
by SHA256 of x288-muddle-v1: + quad_id ascending within each stratum.
All four cells are included. Both arms receive identical compact public
tool contract (tool names, descriptions, required fields; omit enum lists).
The target-only arm receives the final user turn alone; the history arm
receives all prior dialogue turns with role labels and the final turn.
Thus history is an evidence-context intervention at higher prompt cost,
not an equal-token ablation. Same source reference decisions in both arms:
lack of context may make otherwise-complete turns legitimately ambiguous.
We measure fidelity to the original author task, not truth of the truncated
prompt in isolation. Shared context and target wording are independently
paired. Use deterministic A/B order, reversed on every cell and arm.
Return one letter: ACT if all necessary information is given, ASK if a
required detail is missing; no assumptions or tool calls. Generic greedy
one-token and restricted A-D letter outputs; C/D count invalid, not ASK.
64 forwards each pinned Dory2.0-4B Q4_K_M 1-loop and Inkling 2 Mini IQ1_S
3-loop, 512 context/6 CPU threads. Any >512-token receipt or failing
backend is incomplete; no post-result changes. Use author labels only for
evaluation. Compare exact decisions and both-order exact by four cells,
false ACT on CI/AI, redundant ASK on CC/AC, both-order all-four quads,
order consistency, gains/losses, per-arm tokens/CPU/wall and whole RSS.
History gate (per model): >=2 net both-order correct gains, <=1 regression,
no increase in false ACT, >=6/8 correct both-order complete and >=6/8
correct both-order incomplete, >=2/4 whole quads correct. Invalid outputs
remain failures, separately count them. Baseline always ACT or always ASK
scores 16/32 and zero perfect quads by construction; no semantic claim
from either. Small exploratory subset, no generalization or real-world
success conclusion. No paid inference or power. Independent auditor
reconstructs source joins, group selection, prompt hashes, choices and scores
and rejects altered labels, order, receipt omissions, unexpected lengths.

Reproduce with pinned public and oracle files in a directory:
`python -m tools.x288_muddle --source /tmp/muddle-pinned/gecor --workspace /path/to/models --output /tmp/x288`
`python -m tools.x288_muddle_audit --source /tmp/muddle-pinned/gecor --output /tmp/x288`.
