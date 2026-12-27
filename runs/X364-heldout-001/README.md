# X364: Version-scoped documentation pointers

[Protocol](../../docs/version-scoped-code-memory-protocol.md) · [Source hashes](source-manifest.json) · [Report](report.json) · [Audit](audit.json)

All 328 GitChameleon 2.0 tasks (26 libraries, 81 scopes), two memory regimes (archive all metadata; leave target example out) and 26 unsupported-version probes, four routing choices. Source title/problem and typed scope are input; class/function annotation and exact doc URL are stored metadata. No code generation, supplied code/test execution or document-body retrieval. Scope provenance is not semantic compatibility.

| Archive | Routing | Emitted | Macro recall@3 | MRR | Wrong-scope entries | Candidate comparisons | Score CPU s |
|---|---|---:|---:|---:|---:|---:|---:|
| full | exact | 328/328 | 0.8984 | 0.8933 | 0 | 2032 | 0.023 |
| full | global | 328/328 | 0.8435 | 0.8557 | 333 | 92496 | 0.407 |
| full | latest | 328/328 | 0.4848 | 0.5559 | 547 | 1515 | 0.024 |
| full | library | 328/328 | 0.8557 | 0.8669 | 297 | 5780 | 0.044 |
| leaveout | exact | 304/328 | 0.5188 | 0.5152 | 0 | 1835 | 0.026 |
| leaveout | global | 328/328 | 0.5071 | 0.5112 | 471 | 92299 | 0.391 |
| leaveout | latest | 327/328 | 0.3623 | 0.4466 | 556 | 1466 | 0.024 |
| leaveout | library | 327/328 | 0.5401 | 0.5356 | 410 | 5583 | 0.039 |
| unknown | exact | 0/26 | None | None | 0 | 0 | 0.001 |
| unknown | global | 26/26 | None | None | 78 | 7332 | 0.029 |
| unknown | latest | 26/26 | None | None | 63 | 92 | 0.004 |
| unknown | library | 26/26 | None | None | 76 | 282 | 0.002 |

Exact-scope full recall 89.84% vs library-only 85.57%; exact-scope candidate comparisons 97.8% fewer than global (these are scoring comparisons, not whole index scans). For independent target-example-out reuse, exact scope recall 51.88% vs library-only 54.01%; attainable ceiling within exact scope 59.86% and 88/328 cases with no recoverable references. Unknown scope exact routing emitted 0/26. Index built for each leave-one-out task; build CPU 1.421s; actual total score/build CPU 2.610s. Per-query comparison counts should not be mistaken for whole-run overhead.

Full archive includes the target and is a lookup test, not held-out task generalization. Leaveout shares libraries and versions, not cross-library transfer. URLs can document a different library relevant to a workaround; wrong-scope entry means wrong **record provenance**, not necessarily an incompatible document. No authority to execute code. Gates {'full_comparisons': True, 'full_coverage': True, 'full_recall': True, 'full_scope': True, 'leaveout_recall': True, 'leaveout_scope': True, 'unknown': True, 'audit_and_corruption': True}. Independent scalar rank reconstruction across 2728 rows and deliberate corruption rejected. 11 contiguous receipt arrays; reassemble in order, sorted-key indented JSON with newline. No training, power or paid compute. First process failed before any report was serialized because exact vocabulary has 26, not 25 libraries; [structural correction and original failure](preflight-failure/). No informative outcomes were viewed and all exact scopes retained. Original preregistration unchanged. Failed-run CPU not measured; measured corrected score/audit/negative audit process receipts in timings.json.
