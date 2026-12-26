# X236: first-release audit hits a source-admission wall

**2/4 gates; no measured recall or confirmed temporal aggregation.** Four new runs of one public task (rz-e05), after a separate development example. The author's rubric distinguishes first figures shared from later corrected values. We froze the narrow extractor and then manually annotated direct recipient-exact Gmail send markers from the four files before executing the extractor. No source code, external tools or actual payments/messages were executed.

| Measure | Count |
|---|---:|
| Direct source send markers to the intended recipient | 8 |
| With complete parseable result JSON and nonempty ID | 0 |
| Explicit pair tuples in unconfirmed send text | 12 |
| Ambiguous retrospective affirmations excluded | 2 |
| Eligible strict manual gold tuples | 0 |
| Wrong/extra extracted tuples | 0 |

All 8 exact-recipient markers had truncated result strings, including results that may contain a visibly intact leading ID. The frozen admission policy required full JSON, so no source marker passes. This is **not 100% precision, recall, first-release correctness or task failure**. Recall is undefined, and temporal aggregation has no confirmed support. Zero invented facts and 6/6 controls pass, but do not rescue the gate. Independent ordinal census agrees with manual annotations. Three traces contained direct messages in scope, one did not. The latter may use other channels/recipients; indirect delegation is intentionally outside the registered scope.

Exploratory, unconfirmed-text-only diagnostic: 9 of 12 possible narrow rubric-run outcomes have pairs before cutoff, 7 correct against fixed rubric r02/r03/r04 at both first and latest, 2 incorrect, 3 unknown. One unit's July amount changes (conditional rubric r01 excluded). This is a direct-text projection, not a receipt, result admission, independently graded official task or evidence of actual delivery. The development example showed an initial incorrect figure followed by a correction, but is excluded from the fresh evaluation. No general semantic or accuracy claim.

Whole local audit 0.0175s, peak RSS 13596 KiB; manual annotation and download time excluded, no energy measurement. Dataset is public fictional task; no raw text/contact details published.

[Protocol](../../docs/cooperation-first-release-protocol.md) · [manifest](source-manifest.json) · [manual annotation](manual-annotation.json) · [audit](audit.json). Extractor freeze 4b996f45ce1717ef3d0be121f53f872fdf11da70; source pin 1766214ef1f6b630d994ccc9a204fd00ca1746a5; manual annotation 0121153091b882226dd563eaf1b232f8f84bf401; scoring freeze eb1eef2b0ad91486b6190a3203c4cb81847c18b6.

Reproduce after downloading verified source files and the pinned development trace:
```sh
python -m tools.x236_run
```

Next: separately preregister conservative recovery of a complete top-level result-ID member terminated before a publisher truncation marker; distinguish a result ID from an authenticated receipt. Improve semantic parsing only on development traces, then freeze and test disjoint traces. Do not retroactively change X236 admission.
