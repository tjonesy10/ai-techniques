# StateGraph: learning support dependencies before exact revision

Primary source: Yiqi Wang et al., [A State Change Is Local, Its Consequences
Are Not](https://arxiv.org/abs/2611.02912v1), 2 November 2026. Reviewed
primary PDF via alphaXiv, §§3–6, Tables 1–9 and Appendix B/C/D. Code lookup
returned no implementation or community replication. All paper results
are author-reported; no reproduction or measured power.

## Mechanism

Extract versioned, scoped claims and their evidence, then propose candidate
support links using provenance, execution inputs, shared context, linguistic
cues and time. Infer direction and type, and test whether a dependent claim
still holds when the putative premise is withdrawn. A strict dependency
requires loss of support in the verification context. Weak dependency
becomes uncertain when unsupported; unrelated nodes are unchanged. On
revision, a surviving independent and scope-compatible support path keeps
a dependent claim current. Otherwise strict dependencies become stale or
need recomputation. Recheck pending actions against current premises.

This decomposes **dependency discovery** (ambiguous, model-proposed) from
**propagation** (can be deterministic when support versions and rules are
provided). X290 already tested exact incremental propagation on declared
acyclic supports; it did not discover supports from language. In the
compound architecture, use explicit execution provenance first. Semantic
and counterfactual proposals for previously unrecorded dependencies should
be tentative until independently validated, not accepted as proof because
the same model endorsed them twice.

## Results: different boundaries must not be collapsed

DeepSeek-v4-Flash with thinking disabled throughout. StateChangeBench has
50 author-constructed English cases: 10 depth 0; 15 each depth 1 and 2;
10 depth 3+, with 17 hard negatives and 36 action-consequence cases.
Impact F1 excludes direct roots and depth-zero cases, and pools counts
within depth before weighting strata by case counts.

| Metric | StateGraph | Matched comparator | Location |
|---|---:|---:|---|
| Direct update accuracy (%) | 84.9 | 82.7 CUPMem | Table 4 |
| Stale detection (%) | 86.5 | 80.3 CUPMem | Table 4 |
| Candidate recall / typing recall / verification F1 / final edge F1 (%) | 62.5 / 47.0 / 55.5 / 61.7 | no listed matched edge baseline | Table 5 |
| Impact F1 depth 1 / 2 / 3+ (%) | 82.7 / 79.3 / 75.1 | 75.8 / 62.9 / 49.1 CUPMem | Table 6 |
| Weighted impact F1 (%) | 79.5 | 71.5 CUPMem + Cascade; 64.3 CUPMem; 63.6 Mem0 + Cascade; 59.5 full context | Table 6 |
| Over / under-invalidation (%) | 5.2 / 10.8 | 7.9 / 18.4 CUPMem + Cascade | Table 6 |
| Closure violation (%) | 7.6 | 17.8 CUPMem + Cascade | Table 6 |
| End-to-end tokens and seconds per case | 12.5K / 92.0 | 90.6K / 340.6 CUPMem; 6.0K / 59 full context | Table 6 |

Final edge F1 and impact F1 measure different sets and cannot be
interpreted as successive accuracies or independent validation. Table 8
removing counterfactual verification reduces impact F1 to 65.9 while
raising over-invalidation to 19.0 (10K tokens, 76 s). Removing alternative
support reduces F1 to 68.2, over-invalidation 21.0 (11.7K tokens, 87 s).
Without conservative revision: F1 62.8, over-invalidation 25.0. Without
cascade propagation: F1 45.6 and depth 3+ F1 17.9. LLM-only uses 7.5K
tokens/60 s, impact F1 46.7. This supports source-specific benefit, not
free improvement: full StateGraph consumes ~2.08× full-context tokens
and ~1.56× its latency; against CUPMem it is ~86% fewer tokens and ~73%
less latency. Totals cover all LLM stages, not measured hardware compute
or cost per accepted outcome. Table 4 costs repeat Table 6, not separate
direct-revision measurements.

Table 7 public memory state-answer accuracy: StateGraph 53.9 LongMemEval
vs Mem0 51.3; 52.0 STALE vs CUPMem 51.7; 36.6 MemoryAgentBench vs A-MEM
43.1. Five of six point estimates lead listed baselines, but no significance
tests. Crucially, the authors did **not** report action-decision results
or premise-gate ablation because retained aggregation was incomplete.
Number of repeated runs and double-annotated subset size were not
preserved. Dependency type agreement kappa .5583; state status .7915.
No small-model or production action-authority evidence.

## Decision for the lab

Do not replace version-exact support propagation with a second unconstrained
LLM. Test discovery separately: use previously unseen histories whose
dependency topology and independent supports are generated independently
of the rendered text; include lexical decoys, reversed direction, shared
value but distinct source, weak support, scope exceptions, and late
alternative support. Compare cheap declared-edge extraction, lexical
candidate links, a model adjudicator, and oracle graph ceiling; calibrate
on training histories only. Score edge direction/type and full after-event
state/action-precondition exactness under a fixed graph-update boundary.
A model finding a relation must not authorize effects. Independently
verify proposal receipts and retraction consequences, including missing
edges and mutually supported cycles; source reports no independent
guarantee against correlated model errors and leaves cycles open.
Start after X293–X295 distinguish literal mutation recognition, admission
and rolling-state deterioration. This is a proposed follow-up, not a
reproduction of StateChangeBench (only one case and the construction
specification appear in the paper).
