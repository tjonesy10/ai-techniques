# X42: loop depth, representations and measured resource tradeoffs

Preregistered before inference. Two hash-verified publisher 0.6B base
checkpoints ARLoop and its PreNormLoop control, local CPU BF16, 4 threads,
same tokenizer. 16 hand-authored arithmetic expressions with exact single
digit answers: four one-operation, six precedence/associativity, six
nested. Render each as conventional infix and fully parenthesized infix.
An independent AST evaluator confirms equality of operator trees and
answers for each pair. This supplies explicit grouping, not privileged
intermediate values or a learned attention mask. The expression already has
unambiguous standard syntax; this diagnostic is not a replication of
Depth Is Not Enough or a general compositional transfer benchmark.

Each model sees each exact pair at 1, 2 and 3 passes (96 uncached forwards
per checkpoint; 192 total). 3 is trained depth; 1/2 are early-exit ablations.
No cache in either checkpoint because PreNorm failed preregistered cache
tolerance. Identical fixed prompt format. Counterbalance the six arms across
cases by cyclic rotation. Constrain the readout to 10 single-digit token
logits (not generated multiple tokens); validate tokenizer boundary for
every possible answer. Record the actual global top token in addition to
the forced-choice digit. No sampling, few-shot selection, adaptive
prompting, or changes to cases based on outputs.

Primary outcomes: exact digit accuracy by model/render/pass/family;
paired gains and regressions between 1 and 3; total forward time,
successful-output-normalized time, token counts, load time and process
peak RSS. Report global top-token accuracy separately; forced choices do
not demonstrate free-form generation. Baselines: exact AST 16/16
(independently verify authored gold), constant 1 (5/16). Costs include
all forwards in each arm; zero correct means undefined time/correct.
Fixed setup, single measurement per prompt, no statistical significance
claim. An arm wins the depth-efficiency comparison only descriptively
if equal or higher accepted count at lower aggregate runtime and no
degradation in paired outcomes; complexity should not beat the exact
solver in this domain. Do not infer energy from time, or total dollar cost
from zero paid API spend. Record cold load separately.

Five corrupt log controls must be rejected (gold, prediction, prompt,
invalid probabilities, missing row). Hard stop 180s per checkpoint after
assets ready; retain partial failures honestly. No paid model calls,
no generated code execution. Data and scripts committed before inference.
