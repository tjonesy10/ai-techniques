# Iterated distillation and amplification

Status: research track; no local IDA training or result. [Christiano, Shlegeris and Amodei (2018)](https://arxiv.org/abs/1810.08575v1) propose decomposing questions among multiple calls to a learner, then distilling the combined answers into the next learner. The reported trials use hand-coded decomposition on algorithmic problems, not a successful real-world scalable oversight demonstration.

## Hypothesis

For bounded benign tasks, an independently checked decomposition can generate reusable supervision, and a distilled smaller specialist may amortize the cost of repeated deliberation. More rounds may instead propagate errors or lose capabilities. This is distinct from RL and ordinary teacher/student distillation, and can be combined with the [decision models](decision-models.md) and [multi-agent organizations](multi-agent-organizations.md) tracks.

## Proposed experiment

Use two frozen families of exact-checkable arithmetic and finite symbolic problems. Reserve disjoint train, validation and held-out task generators/seeds. Use a simple deterministic reference; compare direct supervised training with equal sample budget, single-round distillation, inference-only decomposition, and at most two predeclared amplification/distillation rounds. Freeze participants per round; check decomposition coverage, intermediate labels and final answers with a separate reference implementation, never the teacher itself. Deliberately corrupt intermediate labels to test the verifier. Do not publish/promote a student solely because it matches its teacher; require improvement on external held-out tasks and no regression on earlier tests. Report all failed or rejected rounds and human review effort. Count generation, teacher calls, training, verification, deployment latency and amortization volume; no measured watts. Scope to supervised, reviewable benign skills and explicit stop conditions; no unrestricted self-modification, autonomous promotion, or permission expansion.
