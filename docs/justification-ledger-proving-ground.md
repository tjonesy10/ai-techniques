# X290: provenance-aware belief revision under coincidental equality

Inspired by Raghavendra et al. [arXiv:2612.18963v1](https://arxiv.org/abs/2612.18963v1),
but tests an independent controlled extension, not SGD-RA. The paper
matches literal values to infer dependency edges; we assume an explicit
versioned dependency contract and test beyond copies. Distinguish a fresh
observation with the same value from reactivation of the earlier specific
source version. This strict lineage policy is a choice, not a claim about
all dialogue semantics. Derived beliefs require exact support versions, not
only equal values. New independently stated observations supersede a prior
derived belief; explicit revert selects the specified old version. Value
equality of a different observation never silently restores provenance.
No effects outside the synthetic world.

Generate 36 worlds (three sizes N=64,128,256, four dependency topologies
chain, sparse-tree, fanout, multi-support, three seeds). Keys 0..N-1,
nodes initial version0, integer values; roots 0..7. Each later key depends
on earlier keys; single support set (copy or sum of 2) except multi-support
has separate equal-valued initial parent alternatives. Explicit
transformation and value consistency checks for initial nodes. Use fixed
random.Random(29000+1000*topology+100*size_index+seed). Keep all nodes
immutable. Initial nodes selected. A node is live if selected for its key
and either premise or any support list contains only live version IDs.
Versions are key-local; no arbitrary cyclic input; test malformed events
with out-of-range key, nonexistent version or self/forward dependency.
Events 18 per world: six fixed triples: assert fresh value (including
same-value), independent restatement at a derived key, explicit revert
root to initial version. Root keys 0..5 in ascending rounds; restated
derived key 8+seed offset chosen from precomputed fanout descendants (or
fallback key 8+round modulo n-8). Alternating actual changed value and
same-value assertion; restatement always equal to original derived value
plus 1 (distinct direct source). Every event re-evaluated; no skipping final
state or reclassifying failed baseline.

Compare: (1) Full exact topological re-evaluation of selected version after
each typed event; (2) Incremental topological propagation from changed
key through indexed dependency descendants, visit a key only when parent
live-node identity changes, maintain live map; (3) value-equality policy
with live key/value instead of exact version identity, otherwise same
update events. Source equality is a baseline, not the paper's exact
algorithm. All share explicit version selection; no extra source
information for one solver. Independent recursive event replay checks each
step's full live-version map, including zero/false retractions and false
restoration, and rejects corrupt live IDs, value and missing receipt.
Report all 648 after-event oracle states; 1,944 policy outcomes. Counts of
wrong live states, unjustified active nodes, missing valid nodes, baseline
coincidental restoration, logical key evaluations, CPU/wall per policy and
retained version counts. Incremental gate: zero state disagreement, >=50%
fewer aggregate key evaluations and >=1.25x aggregate CPU speedup vs full
exact. Report topology/size strata, including dense fanout where propagation
may lose. No model calls, power, paid compute or generalized causal claims.
No general cyclic truth maintenance; forward/self reference rejected.

`python -m tools.x290_ledger --output /tmp/x290`
then `python -m tools.x290_ledger_audit --output /tmp/x290`.
