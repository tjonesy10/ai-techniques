# X618 — error-targeted rule discovery did not improve prediction

[Preregistered protocol and implementation](https://github.com/tjonesy10/ai-techniques/commit/8663a2bee00548978c8487dbec63ac09f2030225), [protocol](../../docs/trace-led-fit-repair.md), [receipt](receipt.json), [source replay](source_replay.json).

The exact X617 source, memberships and sequence digests replayed, and all six gates passed. From the 256,117 fit rows, 179,496 were assigned to base fitting (14,347 documents), 52,060 to proposal mining (4,173 documents), and 24,561 to calibration (2,070 documents). Repair scoring: 25,470 next-event pairs from 2,510 later documents. The assessment cohort was excluded from sequence capture. Source: [BPI Challenge 2019, CC BY 4.0](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1).

| Arm | Calibration correct (24,561) | Repair correct (25,470) | Repair CPU s |
|---|---:|---:|---:|
| Global mode | 6,152 | 6,997 | 0.008024 |
| Last event | 14,853 | 15,464 | 0.016000 |
| Suffix backoff | 18,952 | 19,366 | 0.015929 |
| Typed state | 17,518 | 18,546 | 0.023999 |
| Fixed categorical tree | 17,480 | 18,357 | 0.011996 |
| Uniform residual mining | 18,952 | 19,366 | 0.023942 |
| Error-targeted residual mining | 18,952 | 19,366 | 0.023886 |

Suffix backoff selected on calibration, reaching 76.03% repair accuracy. At 2,048 proposal examples each, uniform found 112 distinct candidates; targeted found 294 (2.625x). Neither arm's candidate passed the frozen independent calibration minimums, so both were identical to the base policy. Paired document-bootstrap intervals were [0,0] against uniform and suffix. Neither the accuracy nor cost adoption gate passed; the single tiny CPU timing is noisy, and no speed superiority is claimed. Targeted discovery requires scanning all 52,060 proposal labels for baseline errors, so equal proposal size does not establish equal total label acquisition cost. No genuine new rule survived; this is a development negative, not a failure of the integrity protocol.

Fit+discovery 1.296 CPU seconds, source replay 113.640 CPU seconds, shell total 115.644 CPU seconds and 120.780 wall seconds; acquisition peak RSS 319,644 KiB (not whole-program peak). The first attempt to invoke an absent /usr/bin/time failed before Python started; shell time worked. All raw data and inferred rules stayed local/ephemeral; no emitted sequence, position, document or activity values. Four synthetic regression tests passed. This is a public historical dataset with sequential dependencies, not independent new human tasks. No model or energy measurements.

```sh
python3 -m unittest discover -s tests -p test_x618_fit_repair.py -v
timeout 480s python3 tools/x618_fit_repair.py
```

Next: keep simple suffix predictor; do not loosen the gate or retry on this scored repair set. Before a future policy, use only the fit cohort's diagnostic error strata to investigate history features outside the small grammar and freeze a fresh development split or independent source; preserve assessment for a single fixed final comparison. Observe predictive uncertainty and economics before attempting neural compilation.
