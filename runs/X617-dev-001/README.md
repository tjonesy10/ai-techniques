# X617 — fit/repair-only next-event prefix admission

[Preregistered protocol and implementation](https://github.com/tjonesy10/ai-techniques/commit/2772143f565d6eafb18e7a279e4919a1e18cc486), [protocol](../../docs/trace-led-prefix-admission.md), [receipt](receipt.json).

Source: van Dongen, BPI Challenge 2019, [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), CC BY 4.0. All six gates passed. The exact historical archive, strict census, chronology and membership hashes replayed before a second streaming pass admitted selected event sequences.

| Cohort | Documents | Traces | Events | Next-event pairs | Suffix 2 | Suffix 3 |
|---|---:|---:|---:|---:|---:|---:|
| Fit | 20,590 | 64,409 | 320,526 | 256,117 | 191,841 | 135,954 |
| Repair | 2,510 | 8,401 | 33,871 | 25,470 | 17,777 | 11,940 |

Every adjacent pair is counted once; suffix availability agrees with independent closed-form accounting. No EOF targets. Assessment and quarantined sequences were never captured by the prefix extractor (structural census does parse activity values for aggregate validity). No model, rules fitted, predictions, or exported raw records; no claim of independent annotation or unseen-source generalization. The document exclusion policy of X611 remains unchanged. The source is public and all results are development evidence.

Four synthetic regression tests passed; second-pass isolation verified by changing reserve sequences without changing fit digest. Total 108.097 CPU seconds, 120.017 elapsed, 132,948 KiB peak RSS. Original archive removed by temporary-directory cleanup.

```sh
python3 -m unittest discover -s tests -p test_x617_prefix_admission.py -v
timeout 480s python3 tools/x617_prefix_admission.py
```

Next: freeze a full fit-only mode, suffix backoff, typed-state and capped shallow tree baseline candidate grammar; compare targeted residual repair against matched uniform mining on repair only. Assessment activity sequences remain excluded until fixed learners, thresholds and independent scorer are frozen. Count errors per document and full learning/verification costs.

Repository checks: 5,000 corpus records, preregistration and Markdown links, generated findings/frontier/site all passed. Full suite not rerun for this narrow slice.
