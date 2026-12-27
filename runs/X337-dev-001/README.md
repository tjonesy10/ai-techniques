# X337: Global screening and independent release witness

[Frozen protocol](../../docs/screened-transfer-challenge-protocol.md). Fresh 64 synthetic streams of six tasks. Global screen evaluates all 48 candidates on 12 training rows before 8 full fits; prior screen allocates part of the budget to a recently relevant family only if cheap global evidence supports it. Independent eight-label extrapolation witness gates proposals without shaping search or prior. Hidden 64 interpolation and 56 extrapolation rows never participate in selection.

| Policy | Hidden transfer correct | Shift correct | Candidate-row work | False releases dev→witness | Good releases dev→witness | Acquired witness labels | Outside library releases |
|---|---:|---:|---:|---:|---:|---:|---:|
| reset | 90/320 | 20/64 | 410,320 | 0→0 | 90→88 | 720 | 0 |
| guarded | 173/320 | 11/64 | 321,392 | 1→0 | 173→171 | 1392 | 0 |
| screen_global | 256/320 | 64/64 | 391,168 | 0→0 | 256→254 | 2048 | 0 |
| screen_prior | 256/320 | 64/64 | 391,168 | 0→0 | 256→254 | 2048 | 0 |

Preregistered gates: screen_global: 7/7 (none failed); screen_prior: 7/7 (none failed). Candidate-row work charges screening, full fits and explicitly acquired witness labels, not FLOPs. Count correct proposals separately from accepted good releases. All 64 warmups per arm are included in CPU and audit but excluded in transfer table; full run retained 1,536 rows, 26,528 candidate fits; 2,499,136 candidate-row operations. No claim of general learning from these supplied feature families.

NumPy 2.2.6; one BLAS thread; measured elapsed 0.6814s, fixture CPU 0.1042s, hidden scoring CPU 0.0288s. Decision CPU per arm including warmup:

- reset: 0.141578s
- guarded: 0.120563s
- screen_global: 0.143651s
- screen_prior: 0.139758s

All rows deterministically regenerated and deliberate altered score rejected. Independent witness costs data and can still miss unsampled violations. Out-of-library tasks require expanding the hypothesis family, not simply more within-family search.

[Report](report.json) · [Audit](audit.json) · [Rows](rows.jsonl)
