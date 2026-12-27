# X359: Code reasoning with a bounded symbolic interpreter and actual model fallback

[Protocol](../../docs/code-execution-routing-protocol.md) · [Report](report.json) · [Source and model prompts](manifest.json) · [Audit](audit.json)

A first-party bounded Python AST interpreter evaluates the official 800 CRUXEval source functions without executing external source code, then compares order-swapped binary answer choice on 12 statically admitted and 12 rejected examples using actual Dory2.0-4B and Inkling 2 Mini logits. This is not official generative pass@1; distractors are same-type source outputs, nearest rendered length. The hybrid takes the interpreter output only if it equals exactly one candidate; otherwise falls back to the semantic mean of two label-order forwards.

Full source interpreter statically admitted 470/800, emitted 455/800 (56.88%), 455 correct, 345 abstained, 100.0000% agreement conditional on emission. CPU 0.148111s (800 interpretations only). Source labels are reference observations, not general correctness proof. 

| Backend | Group | Complete pairs | Short candidate correct | Model correct | Hybrid correct | Consistent correct/answered | Interpreter used | Wrong interpreter choices | Mean order gap |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 | admitted | 12 | 7 | 7 | 12 | 2/3 | 12 | 0 | 0.6892 |
| dory1 | rejected | 12 | 6 | 7 | 7 | 2/2 | 0 | 0 | 0.6517 |
| dory1 | pooled | 24 | 13 | 14 | 19 | 4/5 | 12 | 0 | 0.6705 |
| inkling3 | admitted | 12 | 7 | 11 | 12 | 5/5 | 12 | 0 | 0.2964 |
| inkling3 | rejected | 10 | 4 | 9 | 9 | 7/7 | 0 | 0 | 0.2374 |
| inkling3 | pooled | 22 | 11 | 20 | 21 | 12/12 | 12 | 0 | 0.2696 |

Per-order raw choice: dory1: order 0 23/24, order 1 4/24; inkling3: order 0 22/22, order 1 12/22.

| Backend | Paired measured forward CPU (s) | Modeled avoided CPU | Modeled avoided forwards | Actual whole wall (s) | Actual whole CPU (s) | Peak RSS KiB | Exit |
|---|---:|---:|---:|---:|---:|---:|---:|
| dory1 | 930.910 | 448.781 (48.2%) | 24 | 164.627 | 935.125 | 3,271,640 | 0 |
| inkling3 | 4594.304 | 2669.954 (58.1%) | 24 | 900.316 | 4661.146 | 7,198,796 | 124 |

All collected model forwards were actually run for research. Saved forward CPU is counterfactual, excludes interpreter cost, loading, fallback orchestration and transport; not observed end-to-end savings. Actual process totals include model loading and other overhead. Complete paired receipts only in pair results. Run completion: False; Inkling returned 44 of 48 requested forwards at the 900-second cap. Audit reconstructed 92 raw model rows and 46 complete pairs, plus 800 source interpreter records; rejected intentionally corrupted probability row. Gates: agreement=True, coverage=True, dory1_admitted_no_wrong=True, dory1_avoided_cpu=True, dory1_hybrid_accuracy=True, inkling3_admitted_no_wrong=True, inkling3_avoided_cpu=False, inkling3_hybrid_accuracy=False, audit_and_corruption=True.

**Scope:** Restricted grammar, reference labels, source exposure unknown; two-label forced choice and source-derived distractors are easier than general program synthesis or proving arbitrary source. Actual inference cost depends on model and program token counts. No external code execution, model training, paid compute, or power measurement.
