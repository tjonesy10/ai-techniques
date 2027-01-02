# X670: larger disjoint rule diagnostic

**Gate fails.** The frozen X669 veto catches 14 of 32 incorrect literal
proposals (43.75%) but leaves 18 wrong and withholds 153 correct ones.
The earlier zero-error validation sample gave false reassurance; it had
no error exposure. Do not authorize model bypass on this guard.

| Arm | Correct | Wrong | Hold |
|---|---:|---:|---:|
| combined | 7885 | 18 | 2019 |
| echo_veto | 7988 | 26 | 1908 |
| expanded_veto | 7931 | 22 | 1969 |
| hold_all | 0 | 0 | 9922 |
| literal | 8038 | 32 | 1852 |

Correct retention: 98.10%. Expanded-only veto: 103 correct
and 8 wrong withheld; echo-only: 46 correct and 4 wrong; both: 4 correct
and 2 wrong. All 9,922 choices replay exactly with alternate sequence
matching and a separate recount (same author, not independent reviewer).
11,679 publisher train rows; 1,565 invalid, 42 prior overlaps, 150
within-split duplicates. Test and validation assessment labels untouched.
This public training split is not a model pretraining holdout or proof
of safety.

Five paired cached-field passes: median CPU 0.323132 s
literal vs 0.639970 s combined (1.98x).
CPU per correct proposal 40.20 vs
81.16 µs, excluding parsing and downstream
verification. Shared preparation CPU 8.273 s; grade/replay
CPU 4.730 s. No model forwards or energy measurement.

[Protocol](../../docs/sciq-veto-train-diagnostic.md) and implementation
frozen at e6472f9e0bbcfba0ba301a70e4c009831b688ebe; predictions frozen at b43b852e6fbfee9b5d444ea61314166dc13e21b0
before grading. Reproduce with the three pinned parquet files:
`python -m tools.x670_sciq_train_diagnostic prepare TEST VALIDATION TRAIN RUN`
then `python -m tools.x670_sciq_train_diagnostic score TEST VALIDATION TRAIN RUN`.
Eight existing guard regressions and four diagnostic tests pass, including
mutated choice and roster-hash rejection. Diagnostic tests were added
after grading and do not modify the frozen guard or scoring code.

Next: inspect residual errors on this diagnostic corpus only and assess
whether distinct semantic evidence checks can detect them, using a new
external source for future evaluation. Keep unchanged literal proposals
as hints, not authority; model agreement alone is not independent proof.

[Retrospective error analysis](diagnostics/README.md): all 32 failures and nine correct vetoed counterparts inspected; six residual errors have weak evidence, eleven require semantic binding, one apparent reference issue. No new scoring or guard.
