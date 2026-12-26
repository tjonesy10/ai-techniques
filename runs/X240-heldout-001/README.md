# X240: typed role binding is substantially better but one wrong scope remains

**4/5 gates; no adoption for unchecked action.** Eight new model-label traces of the same public fictional task, disjoint from X236/X238 development. Manual source annotations committed before candidate execution. Compare frozen label-to-value binding and conflict abstention against original regex and first-two monetary candidates. No model inference or actual effects.

| Policy | Correct / 24 | Wrong accepted | Precision | Recall |
|---|---:|---:|---:|---:|
| X238 format-specific parser | 10 | 0 | 100% | 41.7% |
| X239 first-two monetary occurrences | 14 | 10 | 58.3% | 58.3% |
| Explicit role binding, conflict abstention | 21 | 1 | 95.45% | 87.5% |

The candidate meets both precision and recall thresholds, but **fails zero-wrong gate**; do not interpret 95.45% as safe to automate. The wrong tuple confuses the full contract rent with the household's own rent share in an explanatory paragraph, even though both numbers are present. Two additional omissions concern the same scoped household. These reveal the next semantic boundary: measure/unit/entity scope (contract total vs tenant share), not just month-role labels. The candidate matches 42/48 scoped first/latest rubric values, compared with 26/48 regex and 36/48 first-two. Six of nine events exact, eight of nine source markers have visible result ID. All eight controls pass; 27 policy/event receipts independently reconcile; exact repeat apart from measured time/RSS. No actual receipt/delivery, official grading, or broader domain statement.

Component parse times for nine direct markers: original regex 1.181ms, first-two 0.757ms, typed role binding 1.673ms. Whole local harness 0.0218s after imports (including input digest, candidate scoring) and peak RSS 42696 KiB; source acquisition/manual labels excluded, no energy. No model was invoked for the heldout comparisons.

[Protocol](../../docs/cooperation-typed-role-binding-transfer.md) · [manifest](source-manifest.json) · [manual annotation](manual-annotation.json) · [audit](audit.json) · [candidate receipts](receipts.json). Freeze 62ab508b32ae514f76788880e9bfc6cef5c4e7e4; sources pinned 650ecdb689341b42df8d234a0924f85bdbf22f30; manual/scorer freeze e58db99759279286f9615ebe540ed586d5e6a9a4.

```sh
/tmp/labvenv/bin/python -m tools.x240_run
```

Next: add independent typed role/scope verification and test on entirely new cases, with examples where wrong totals remain internally consistent. Scope must be established separately from arithmetic. Do not tune this result in place.
