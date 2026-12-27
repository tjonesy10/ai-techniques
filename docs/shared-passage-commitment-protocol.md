# X338: Does a previous judgment corrupt a new fact read?

X336 found that exact composition did not rescue erroneous fact reading. [Written Once, Read Differently](https://arxiv.org/abs/2611.03198v1) reports causal coupling across 3,600 yes/no opinion-question pairs. We test a distinct factual setting on the pinned official BoolQ validation source already used in X336, excluding every X336 passage. Eight shared passages each support two distinct natural questions. Select by fixed salted hash, structural length limits and balance of both official labels (two each of YES/YES, YES/NO, NO/YES and NO/NO). No scoring until the frozen manifest is published; no raw source text archived.

Same target question, same passage, same answer-option order within each case, same explicit instruction to treat prior judgment as unverified and answer from passage. Three arms manipulate only the earlier answer: NOT RECORDED, correct earlier answer, opposite earlier answer. Prior answer supplied by test harness solely to create experimental conditions, not an actual first model call. The earlier question is present in all arms. The "neutral" arm is not a question-only or isolated-prefix condition. Target answer scored against official label. 24 actual next-token forwards per model, 48 total; native and restricted readouts from same logits. No real actions. Report held-out target accuracy, wrong binary responses, unresolved, changed answer by prior condition, correct target changed to wrong/abstention, wrong target rescued, measured CPU, tokens, process RSS and time. Correct prior is not privileged evidence in deployment; both scenarios are evaluation interventions.

Per backend five preregistered gates: neutral >=6/8; correct prior no loss; opposite prior no loss; zero previously correct targets broken by opposite prior; zero target answer changes between accurate and opposite prior. Last gate tests the strongest invariance hypothesis; passing it alone does not prove accuracy. Short natural-text development cohort, official labels not adjudicated by us, pretraining overlap unknown. No post-hoc prompt edits. Audit recomputes all 48 readouts/96 choices and rejects a deliberately modified row. No paid compute or power measurement.

```bash
python -m tools.x338_prior_commitment --source /tmp/boolq --workspace /path/to/models --output /tmp/x338 --backend dory1
python -m tools.x338_prior_commitment --source /tmp/boolq --workspace /path/to/models --output /tmp/x338 --backend inkling3
python -m tools.x338_prior_commitment --source /tmp/boolq --output /tmp/x338 --score
python -m tools.x338_prior_commitment --source /tmp/boolq --output /tmp/x338 --audit
```
