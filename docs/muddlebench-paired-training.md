# X289: source transfer of paired clarification training

X285 showed that an inexpensive missing-premise detector can learn source
artifacts. MuddleBench (arXiv:2612.05041v1) offers matched four-cell tasks
with recoverable surface ambiguity and missing critical information varied
independently. Test whether paired contrastive training teaches a more
transferable sufficiency decision than ordinary text classification.
Source revision
[f53ba57da979804858da42e600c3788646dc4d06](https://huggingface.co/datasets/McmanusChen/MuddleBench/tree/f53ba57da979804858da42e600c3788646dc4d06/main_1929/route_2).
Use the 1,088 source-matched route_2 quads, with pinned public item, author
oracle and splits file hashes. Mixed source licenses; SGD CC BY-SA 4.0.
No source text or model vocabulary exported (source-derived); keep IDs,
labels, scores and measurements, no names, phone numbers or financial
values. No tool execution or actual actions. The file named oracle_private
is released publicly for evaluation; use only item ID, quad ID, cell,
expected decision and shared/prefix hash check. Never use the remaining
oracle fields as features. Author heldout is val union test; train, val and
test must be disjoint at quad level. Train only 522 SGD train quads (2,088
items); calibrate only 84 SGD validation quads. Evaluate frozen policies on
157 SGD test quads and 57 HammerBench test quads (856 items); HammerBench
source is absent from fit and calibration. Other sources excluded, not
claimed as tests. Labels from author benchmark, no generated answers.

Five arms: style-only (standardized length/token/punctuation/number counts);
target lexical ordinary; target lexical paired; dialogue ordinary; dialogue
paired. Text feature pipeline fit on SGD train only: 12k max word unigram/
bigram TF-IDF, 12k max character 3–5 gram TF-IDF, min df 2 each, independent
target and prefix transform for contextual arms; compact per-row
target-prefix overlap and target-to-tool-schema name/description/required
field overlap in dialogue arms. Prefix is role-labeled public text;
no tool output execution. No learned text is exposed to other models.
Use LogisticRegression C=1, liblinear max_iter=1000 random_state=289,
an explicit intercept column. For paired training, add complete-minus-
incomplete feature differences CC-CI and AC-AI per train quad and their
reversals, labels 1 and 0, weight 0.5 each (same total pair loss as original
rows). The intercept column is zero for difference rows; classification
uses only the single item with intercept at evaluation. No paired oracle
or test companions enter features. Ordinary and paired use identical
feature vocabularies and individual training rows.
Each arm reports fixed p>=0.5 ACT and a calibrated threshold selected
from 0,.01,...,1.00,1.01: maximize true ACT on SGD val subject to false ACT
<=10%, ties larger threshold. Threshold 1.01 provides fallback hold-all.
Report per-cell exact, false ACT on CI/AI, false ASK on CC/AC, invalids,
balanced accuracy, full quadruple accuracy; all counts and per-source
costs. Train time, transform+score CPU/wall, model bytes (serialized,
local only, no distribution), process RSS if available. Primary paired
dialogue vs ordinary dialogue calibrated gate: >=10 percentage-point
higher whole-quad accuracy on Hammer, false ACT <=5%, correct ACT >=70%,
no decrease in whole-quad accuracy on SGD, <=2x aggregate transform+score
CPU on test (measured single threads). No after-test retuning. Other arms
and fixed policies descriptive. Always ACT/ASK both 50% balanced and zero
quads. Negative results retained. Independent reader reconstructs source
join, disjoint split, counts, thresholds and every score decision; audit
does not reproduce model training (record separate score receipt).
No power or paid compute.

`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x289_muddle_pair --source /tmp/muddle-pinned/main_route2 --output /tmp/x289`
then `python -m tools.x289_muddle_pair_audit --source /tmp/muddle-pinned/main_route2 --output /tmp/x289`.
