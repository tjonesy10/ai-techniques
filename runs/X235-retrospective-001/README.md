# X235: observable evidence coverage is not a task-success measure

**3/4 gates, adoption fails.** All 48 previously analyzed public transcripts, 24 disjoint paired tasks. This was a preregistered retrospective test of the source's grade marker (not a new holdout or independent grade). Publisher's two selected runs tied in score on 13 tasks; 11 had unequal scores and defined coverage. All proxies share that denominator. Higher proxy means predicted higher score; ties count half.

| Proxy | Concordance / 11 | Rate |
|---|---:|---:|
| Strict exact sender/time/text coverage | 4.5 | 40.9% |
| Conservative recovered coverage | 7.5 | 68.2% |
| Recovered exact-text-only coverage | 8.5 | 77.3% |
| Raw send count | 5 | 45.5% |

Recovery improved strict proxy discrimination by 27.3 percentage points but **missed the prespecified >70% gate**. Its apparent improvement is uneven: cohort X230 3/3 vs 1/3, X232 2.5/5 vs 2.5/5, X234 2/3 vs 1/3. Text-only is a secondary proxy and does not establish identity, exposure or authority; do not promote it to an accepted quality metric after seeing results. Nine pairs differed by publisher pass marker. Source grades are author-reported and not independently scored by this harness. One publisher and two model families, score ties excluded as registered, only 11 comparable pairs. No causal claim or model failure diagnosis. Evidence fidelity is necessary for some audits, but it cannot substitute for knowing what task obligations were fulfilled.

Six controls pass; 44 independent rational comparisons on 11 eligible pairs match; exact repeat excluding measured runtime/RSS. Local harness 0.424s and 26732 KiB peak RSS, including both parsers and grade extraction. No model execution, source tool execution, real communications or energy measurement. Raw trace text not published.

[Protocol](../../docs/cooperation-exposure-proxy-protocol.md) · [source manifest](source-manifest.json) · [audit](audit.json). Freeze 3e93f3d8a5c34098cbe8fd7467c128aa0da35b1e.

Reproduce after verified X230/X232/X234 sources are available at paths in manifest:
```sh
python -m tools.x235_run
```
Next: annotate explicit obligation contracts and distinguish delivery acknowledgements from semantic success.
