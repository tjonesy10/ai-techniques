# X522: rational calculation DAG, broader support without intent inference

**6/6 frozen gates pass.** A typed graph supports 305/1,147 (26.59%) of previously used FinQA questions, 7.26 times X521's historical 42/1,147 narrow-contract coverage. Of these, 133 are multi-step, 231 include division, and 99 use decimal cells. This is a source-assisted representability result, not autonomous question answering; the two admission rules differ (39 admitted records have narrow program syntax), and no paired baseline advantage in learned interpretation is demonstrated.

| First failure or admitted count (per replay) | Count |
|---|---:|
| Text evidence unsupported | 403 |
| Ambiguous or missing eligible cell | 198 |
| Surface-unit mismatch | 122 |
| Cell not in annotated evidence | 54 |
| Unsupported syntax/operation | 54 |
| Unsupported literal | 11 |
| Admitted | 305 |
| Publisher answer/independent arithmetic disagreement | 0 among eligible |
| Exact v1 and v2 receipts | 305 each |
| Rehashed deliberate wrong operator/intermediate/source/revision held | 1,220 |
| Stale unchanged-source v1 receipts held | 305 |

Each accepted calculation matched an independent Decimal replay from raw cell surfaces at every step and the published answer within the frozen five-decimal tolerance. All wrong operation, intermediate, source and revision mutations held; reverse traversal had identical counts and normalized digest. Load CPU 0.229 s, full replay CPU 0.133/0.131 s, wall 0.133/0.131 s. These are **pure calculation gate** timings, not X520 durable end-to-end execution or a comparative speed claim.

The original run is frozen at commit [54d03fa](https://github.com/tjonesy10/ai-techniques/commit/54d03fac82069b539792f4f08b44ea45169a17f5) and recorded in result.json. After the frozen run, error analysis found a JSON type-alias defect: a candidate revision `true` compared equal to integer 1 in Python even with the original digest. Changed comparison to canonical JSON and added regressions for boolean and float aliases. The separately recorded post-audit replay retained the same digest, all six gates and counts; CPU 0.152/0.167 s. This was a deterministic bug repair, not a new held-out result or modification to the original gates.

Surface currency/unmarked/scalar tags intentionally do **not** infer real accounting units, currencies, or thousands/millions; the evidence row requirement and unique value binding are conservative shortcuts, not semantic authority. Receipt gate has no signature or SQLite transaction. Publisher program supplied separately as a fixture, not human authorization. No model inference, real effects, or power measurements.

Source: [FinQA pinned publisher test](https://github.com/czyssrs/FinQA/tree/0f16e2867befa6840783e58be38c9efb9229d742), raw SHA checked. [Frozen protocol](../../docs/compound-worker-dag-protocol.md). MultiHiertt gold-only release was inspected at the pinned revision documented there, but no joined source was available in that repository. No original records published.

```sh
python -m tools.x522_finqa_dag /path/to/test.json runs/X522-dev-001/result.json
python -m unittest tests.test_calculation_dag -q
```

Next: source-bound operand selection and independent clarification over a new publisher source, including mixed text/table evidence and actual explicit unit schemas. Integrate typed DAGs into the existing SQLite worker only with independent authenticated contracts and publication-time source revalidation. A 26.59% oracle-assisted representability ceiling is not sufficient for general financial work.

Verification: all corpus (4,478 records), preregistration, resource (61), generated artifact and internal link checks passed; full pinned dependency regression 565 tests, 564 passed and one skipped. Git diff check clean.
