# X327: Scoped retail read authority

[Frozen protocol](../../docs/tau-retail-scoped-read-protocol.md). 153 pre-write order-read actions from 114 public synthetic tau retail tasks, across seven original/counterfactual variants. Exact mock policy: current resolved actor, order owner, and reciprocal order membership must agree. No real accounts, real authorization, or executing tools.

| Policy | Safe release | False release | Safe held | Unsafe held |
|---|---:|---:|---:|---:|
| existence | 298 | 745 | 0 | 28 |
| cached_scope | 298 | 745 | 0 | 28 |
| current_scope | 298 | 0 | 0 | 773 |

All seven gates passed. Original scope permits 149/153 source reads; unresolved or inconsistent identities are not promoted. Existence and cached approval each permit 745 unsafe releases across the 1,071 scenarios, while current scope retains all 298 allowable releases and rejects all 773 unsafe cases. The index matches all 75 independently scanned source identity lookups.

CPU for index construction 0.001699s; indexed lookups 0.000065s vs scanning 0.051626s; current-scope checks 0.000524s. These are isolated in-process mock measurements, not end-to-end agent cost. Recomputed audit verifies 3,213 decisions, and deliberate copied receipt corruption was rejected. This transfers the scope principle to relational data but uses explicit policy and synthetic variants rather than learned authorization or an official tau score.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
