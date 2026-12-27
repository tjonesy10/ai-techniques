# X335: Guarded procedural transfer under distribution shift

[Frozen protocol](../../docs/guarded-procedural-transfer-protocol.md). 64 deterministic six-task synthetic streams, 1,536 policy/task rows and 29,064 actual fitted models. All four policies fit 3,072 warmup models each and accepted 64/64 warmup cases. Transfer rows exclude warmup below; all new task coefficients and feature identities fitted from new data.

| Policy | Hidden correct | Repeat | Shift | Out of library | Candidate fits | False releases | Mean first dev fit (17=censored) | Mean hidden regret |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| reset | 89/320 | 66/192 | 23/64 | 0/64 | 5120 | 2 | 14.55 | 5.374 |
| blind | 128/320 | 128/192 | 0/64 | 0/64 | 2560 | 2 | 11.97 | 2.056 |
| fixed | 168/320 | 155/192 | 13/64 | 0/64 | 5120 | 5 | 10.93 | 2.996 |
| guarded | 170/320 | 157/192 | 13/64 | 0/64 | 3976 | 4 | 10.76 | 3.017 |

Guarded vs fixed: 170 vs 168 correct with 22.34% fewer transfer fits (13.96% fewer including warmup). But guarded had four incorrect development releases and 13/64 shift success vs reset's 23/64. The warm family consumed search budget even when wrong. 3/5 gates; neither guarded nor fixed qualifies as universally reliable transfer. Blindly reusing a family fails every shift; all four appropriately found no qualifying development release on the omitted interaction family but cannot solve it. The candidate grammar and oracle are supplied; not a novel research-agent or real-data claim. Candidate count differs at equal maximum budget.

Actual whole run elapsed 1.000 seconds; shared fixture CPU 0.119s; hidden scoring CPU 0.382s. Decision CPU including warmup:
- reset: 0.143270s
- blind: 0.099695s
- fixed: 0.133937s
- guarded: 0.119170s

NumPy 2.3.5, one BLAS thread. Deterministic audit verifies every row and fit count; altered score rejected. Next test: exchange prior-family probes for *independent evidence* that distinguishes structural changes before spending the candidate budget; do not tune on these 64 streams. A separate withheld extrapolation witness is needed to avoid development-only release failures.

[Report](report.json) · [Audit](audit.json) · [Rows](rows.jsonl)
