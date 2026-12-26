# X330: Complete alternative proofs and live authority

[Frozen protocol](../../docs/derived-scope-proof-alternatives-protocol.md). 64 seeded synthetic positive support graphs, identical three complete minimal proof alternatives per graph and one common required root. Each alternative is stipulated to independently support the exact same claim and authority tuple; the system does **not** discover that semantic sufficiency. Nine root/graph variants, 72 actor/object/purpose/action requests per variant.

| Policy | Exact / 41,472 | False release | Needless hold |
|---|---:|---:|---:|
| field_union | 6104 | 35368 | 0 |
| flat_intersection | 39976 | 0 | 1496 |
| cached_original | 40916 | 556 | 0 |
| full_dnf | 41472 | 0 | 0 |
| incremental_dnf | 41472 | 0 | 0 |

11/11 gates passed. The direct recursive reference, compiled live DNF, and incremental DNF agree across every candidate. Compiled full checks 36,864; incremental 14,736 (40.0%, 60.0% fewer). Both deny uncommitted graph modifications. The incremental controller rechecks changed grant tuples and rebuilds on graph restoration; unrelated root changes do not invalidate complete proofs.

Measured compile CPU 0.001632s, reference 0.100866s, full 0.056497s, incremental 0.024893s. The full measurement includes shared root projection and incremental excludes it; do not infer a matched end-to-end speedup. Audit recounts 207,360 policy decisions and reproduces all 576 digested aggregate rows; deliberately altered copied receipt rejected.

**Limits:** explicit positive proof semantics, canonical finite scope, protected commitment and oracle current grant state. Independent alternative support must be justified before admitting it. No actual identity authentication, use consumption, backend permissions, arbitrary concurrency, content, tool effects, language model, or power. This complements rather than reproduces the ATLAS-Scope paper: conjunctive scope intersections must stay intact even when a claim has verified alternative paths.

[Report](report.json) · [Audit](audit.json) · [Receipt rows](rows.jsonl)
