# X275: selective recurrent depth using a shallow logit gap

Test if an inexpensive one-loop Dory pass can identify when a four-loop pass
is worth running. X271 found no adoption-level gain from four loops on its
small synthetic task set, but did not test selective escalation on external
questions. This is one concrete frozen-weight compound system, not a
measurement of adaptive depth within one cached forward.

## Cohort and conditions

Reuse pinned OpenBookQA author additional-test questions and independent
main-test labels from X272; exclude all 24 X272, 12 X273 and eight X274 IDs.
Sort remaining IDs by SHA256 of `x275-depth-36-v1:` + ID; first 12 calibration
and next 24 trial. Public lab-new question IDs, no verified pretraining
exclusion. Generator receives no labels. Use same Dory community Q4_K_M
checkpoint and CPU runtime as X271, same model with one versus four loop
override, six threads and 512 context, no external evidence or chat wrapper.
Each raw normalized question/options + Answer: yields one greedy token and
a restricted label from the same logits. Report raw as diagnostic. For each
A–D use maximum finite logit over exact single-token letter/space-letter
variants; ties lexical. Save the four scores, selected label and cost.

One loop runs on all 36 questions; four loops run on the 24 trials only, in
separate processes. This precomputes both potential outcomes to simulate
policies, not a live cascade runner or incremental state reuse. The third
smallest gap between top and runner-up label on the 12 calibration prompts is
the threshold (approximately 25% budget, ties allowed). Calibration labels do
not enter the policy. Route trial to four loops when shallow gap is <= threshold.
The deeper label replaces the shallow label regardless of score; confidence
scales need not match across loops. No threshold selection on trial labels.

## Comparison and budget

On 24 trials compare fixed shallow, fixed deep, cascade, and 32 predeclared
hash-control cascades that select the same number of routed questions as the
gap policy by sorting SHA256 of `x275-control-{seed}:` + source ID, seeds 0–31.
Controls match route count, not compute exactly (case lengths differ).
For cascade and control, charge both shallow and fresh deep forward on every
escalation. Cost is summed recorded case CPU and serial wall, including
observed work for missing outcomes; whole process timing/RSS and calibration
CPU/wall separately, not hidden or counted as two simultaneous model loads.
Source setup/compiler/hashing outside process metrics; hashing may warm cache.
No power or paid compute. 900 s per depth process, no retries. Missing outcomes
fail release and adoption, and unobserved failed case CPU is not zero (whole
process CPU separately retains overhead).

Primary: exact restricted trial correct/24, paired gains/regressions relative
to shallow, route count, CPU per correct answer, comparison with all-deep and
matched route-count controls. Accept cascade provisionally only if all 60
forwards complete, >=2 net additional correct over shallow, <=1 regression,
nonincreasing CPU/correct vs shallow, at most one fewer correct than fixed deep
and lower case CPU than fixed deep, >=1 more correct than mean of 32 control
cascades. No significance claim. All failures/nulls retained. Unknown energy.

Independent evaluator verifies source hashes, 60 prompt hashes, each
restricted label from four scores, gold answers and cost receipts, six
tie/negative/invalid-score controls, and policy calculations. It is not a
separate model run. Reproduce:
`python -m tools.x275_depth_probe --source /tmp/x272-source --output /tmp/x275 --workspace /path/to/models`
then `python -m tools.x275_depth_audit --source /tmp/x272-source --output /tmp/x275`.
Do not redistribute original questions or prompts.
