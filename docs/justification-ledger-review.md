# Justification ledger: retain why a belief is active

Primary source: Raghavendra et al., *Keep the Receipts: A Justification
Ledger Helps Open LLMs Approach Frontier Performance on Dialogue Revision*,
[arXiv:2612.18963v1](https://arxiv.org/abs/2612.18963v1), 11 Dec 2026.
Reviewed primary paper via alphaXiv, Sections 3–6 and Tables 1–8. Authors
say SGD-RA and code will be released; alphaXiv code lookup returned no
implementation. This is not a local replication.

## What to build

Separate language perception from the update authority. One extractor
proposes a typed key/value mutation; a ledger maintains justification
nodes with positive and negative dependencies. A copied value is active
only when the observation it depends on remains active. Direct user
restatements create independent justification. On a revert, old evidence
may become active again without overwriting a subsequent independent
restatement. If the key-reference graph is acyclic and supersession
points from newer to older nodes, topological relabeling is O(V+E).
Cycles need rejection or explicitly defined semantics; ordinary fixed
point sweeps can oscillate.

This directly motivates an improved unification of our existing
retraction-aware evidence records (X09/X12), scoped derivation invalidation
(X64–X66) and exact requested-quantity sufficiency (X286/X287). Do not give
a model authority to mutate the ledger with unverified extraction. A
particularly important open task is detecting what is *still justified*
rather than which text looks similar.

## Author results; not reproduced

SGD-RA has 1,065 revisions derived from SGD; single revision test 334;
later-turn tests 330 and 332. Every-turn joint goal accuracy requires
the entire expected state to be correct at each scored turn. GEPA
prompt optimization used a matched 2,500 metric-call budget per
component/model, with Opus-4.6 proposing prompt changes.

| Model | Tuned flat single, note | Ledger single, note | Flat restate/revert | Ledger restate/revert |
|--|--:|--:|--:|--:|
| Opus-4.6 | .967 | .967 | .976 | .967 |
| Sonnet-4.5 | .976 | .958 | .967 | .958 |
| Gemma-26B | .811 | .946 | .859 | .943 |
| Gemma-31B | .976 | .976 | .970 | .952 |
| GPT-OSS-120B | .910 | .967 | .877 | .973 |
| Llama-70B | .952 | .946 | .653 | .892 |

The strongest benefit is some open models over multiple state changes,
not a uniform improvement. Gemma-31B and Llama-70B receive little or no
single-revision improvement; tuned frontier models already apply the
rule. In the 30-item token audit, Llama-70B restate/revert output dropped
from 2,043 to 41 tokens; GPT-OSS-120B 3,128 to 734. Cost includes extra
prompt optimization; no measured latency/power. The ledger keeps nodes
forever absent compaction. A general selective undo implementation
that re-checks copy conditions matches the ledger.

## Do not mistake a gold-aligned rule for learned causal structure

The author benchmark defines copy edges by cross-service literal value
equality; the ledger uses exactly that rule. With gold input the literal
rule gets .997, broader alias equality gets .919. Inferred edges without
the predeclared literal heuristic produced tuned single-revision JGA
.524/.671/.713/.332 across the four open models. The human pilot found
9% of marked dependents should stay, and the templated restate/revert
scenario was rated unnatural by the two author evaluators. Thus
comparison to frontier within .021 is narrowly rule-following, mostly
with an oracle note naming dependencies. Not evidence of perfect memory,
causal discovery, or broad intelligence. Alias folding and source
label conventions materially affect scores.

## Next proving ground

Extend beyond value equality: make independent values that coincide
with a revised property, transformed dependencies, multiple independent
justifications, multi-generation descendants, explicit restatements,
reverts and unsupported cycles. Compare snapshot, value equality,
full reference graph and incremental only-affected graph updates,
with an independent event-replay oracle. Cache exact projection of
requested decisions; no external action. Use gold typed events first to
isolate ledger semantics, later use Dory/Inkling to extract one
source-grounded mutation rather than regenerate state. Test unknown
semantic links on a disjoint real text source when available. Report
false retractions and false reinstatement separately from aggregate
accuracy, plus CPU, memory and history growth.
