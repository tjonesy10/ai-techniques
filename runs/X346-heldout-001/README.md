# X346: Typed film-year evidence boundary

[Frozen protocol](../../docs/temporal-evidence-boundary-protocol.md). Original author 2WikiMultihopQA, 12,576 dev rows, 48 structurally eligible comparison cases, 47 salt-selected title-disjoint families. Four evidence conditions with both named target documents always present; realistic wrong-year distractors from the original source and missing/sufficient transitions constructed only using author annotations. Both methods share exact question parser and entity-title resolution; first-year baseline and typed relation-bound year witness grammar differ only in extraction. No inference-time author triples or answer labels, no neural calls.

| Method | Current evidence | Correct /47 | Released | False release | Case CPU s |
|---|---|---:|---:|---:|---:|
| first_year | missing | 0 | 45 | 45 | 0.001267 |
| first_year | partial | 0 | 47 | 47 | 0.000820 |
| first_year | sufficient | 42 | 47 | 5 | 0.001267 |
| first_year | redundant | 42 | 47 | 5 | 0.001139 |
| typed | missing | 0 | 0 | 0 | 0.001057 |
| typed | partial | 0 | 0 | 0 | 0.001629 |
| typed | sufficient | 16 | 16 | 0 | 0.002309 |
| typed | redundant | 16 | 16 | 0 | 0.002430 |

Complete four-level chain (hold before, correctly answer after): first-year **0/47**, typed **16/47**. Gates 5/6: no_early: pass; complete: fail; redundant: pass; no_false_complete: pass; chain_gain: pass; cost: pass. An unsupported release is any answer under missing or partial constructed evidence, or any answer/witness mismatch at sufficient or redundant levels. Exact grammar is deliberately restricted; valid source offset does not guarantee unrestricted semantics. Audit reconstructed and independently checked 520 source year offsets in 376 decisions; altered copied row rejected. Narrow domain, selected public source and author labels; no broad QA, autonomy, deployment, cost or power claim.

[Report](report.json) · [Source-offset receipts](rows.jsonl) · [Audit](audit.json)
