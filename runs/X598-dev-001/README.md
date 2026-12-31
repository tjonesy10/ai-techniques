# X598: exact graph-to-answer causal specialist

A small executable specialist now replaces the arithmetic-like graph stage of the earlier typed-source causal workflow, not the language-to-graph stage. The producer and separately implemented oracle agreed on every one of 32,768 exhaustive five-node DAG/query/observed-mask cases. This establishes a bounded implementation check, not proof of causal accuracy of the input graph, general identification, or learned reasoning.

[Protocol](../../docs/causal-backdoor-specialist.md) preregistered at dec37d226aa37f3aa80963b51f914b4505a639d0; producer, oracle, fixtures and measurement frozen at e86a390cde90741f30fbc458f91eecbaaf719ffb before execution. Exhaustively enumerated all 1,024 forward edge subsets on five ordered nodes, four fixed treatment/outcome pairs and all eight permitted observed masks. Two algorithms independently computed all adjustment sets, minimum-cardinality and inclusion-minimal sets, count, skeleton and content-bound conceptual receipt. The independent verification also validated each input and full receipt. No new source access or model inference.

| Measurement | Result |
|---|---:|
| Exact complete receipt agreements | 32,768 / 32,768 |
| Independently verified complete receipts | 32,768 / 32,768 |
| At least one valid backdoor set | 24,192 |
| No valid backdoor set (HOLD) | 8,576 |
| Empty adjustment set valid | 19,648 |
| Total valid subsets across cases | 50,316 |
| Different minimum-cardinality vs inclusion-minimal sets | 6 |
| Explicit independent fixture matches | 9/9 |
| Altered inputs and receipts rejected | 14/14 |

Moral-graph producer CPU 1.905 s (wall 1.907); path oracle CPU 2.030 s (wall 2.031); independent full verification CPU 2.036 s (wall 2.037). Producer includes input validation and receipt hashing, path-only arm assumes valid graph, verification checks both. One separate identical-result replay, four targeted tests. No measured adoption gate, no claim of whole-process speedup, no power, no source interpretation/review cost measured. Both implementations use standard library and simple ordinary code. Graph receipt computation is inexpensive compared to prior Dory inference but tasks and cost boundaries are not identical.

On [X597](../X597-dev-001/README.md) public development cases, all four adjustment-set collections and five skeletons matched the earlier reference after explicit observed-mask bindings; two have no valid backdoor and remain HOLD rather than asserting the publisher's broader nonidentifiability classification. The empty set is valid in one case and is preserved, not confused with the absence of adjustment. Fifth is skeleton-only: an arbitrary pair is supplied internally to exercise graph validation, no adjustment answer is retained or scored. One proxy case remains operationally held despite conceptual adjustment; graph correctness does not establish proxy equivalence or positivity. Frontdoor example explicitly demonstrates why lack of backdoor adjustment does not prove nonidentifiability.

All six preregistered gates passed. See [result](result.json), [timing](timing.json). A receipt is neither an actual causal estimate nor authority to act. Independent path checking assumes the same supplied DAG; neither method discovers actual causal structure. The small exhaustive cohort covers every forward edge subset only for the fixed order and treatment/outcome pair choices, not arbitrary graph sizes or query language. The next move is an independently isolated source-only language-to-graph/observed-variable binding qualification, using X591 reserve separation, not more synthetic sweeps or tuning Dory against X597. Compare exact ordinary graph code with a compiled recurrent specialist only if meaningful cost or deployment advantage can be demonstrated.

## Reproduce

    python -m tools.x598_run > /tmp/x598-result.json 2> /tmp/x598-timing.json
    cmp /tmp/x598-result.json runs/X598-dev-001/result.json
    python -m unittest discover -s tests -p test_x598_backdoor.py
