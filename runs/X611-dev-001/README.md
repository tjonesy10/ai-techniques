# X611 — chronological document cohorts frozen

Preregistered at [4896aa8](https://github.com/tjonesy10/ai-techniques/commit/4896aa800ec65cc78dd8af8b187dc50960bea9b3). [Protocol](../../docs/trace-led-xes-cohorts.md), [aggregate receipt](cohorts.json).

Source: van Dongen, BPI Challenge 2019, [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), CC BY 4.0. Reproduced official archive identity and prior strict XES census. All six gates passed, no next-event labels, fitting or predictions. UTC cuts 2018-07-26 and 2018-10-09 fixed by document-start quantile days before exclusions.

| Disposition | Documents | Traces | Events |
|---|---:|---:|---:|
| fit | 20,590 | 64,409 | 320,526 |
| repair | 2,510 | 8,401 | 33,871 |
| assessment | 12,957 | 42,916 | 203,769 |
| tie_hold | 14,394 | 45,900 | 536,168 |
| crossing_hold | 25,898 | 90,108 | 501,589 |

All 76,349 documents, 251,734 traces and 1,595,923 events accounted for. Two interval classifiers and independently ordered membership digest accumulation agree exactly. Quarantine holds 40,292 documents (52.8%); this conservative cohort is selective and not representative of all workflows. Do not reinterpret tied events or overlapping documents as eligible merely to increase sample size. Separate reference logic is deterministic, not independent source/semantic review.

Four targeted regression tests passed. 65.725 CPU s, 70.581 wall s, 91,140 KiB peak RSS. No raw identifiers, source records, individual timestamps or labels published; temp archive removed.

Run:
```sh
python3 -m unittest discover -s tests -p test_x611_cohorts.py -v
timeout 480s python3 tools/x611_cohorts.py
```

Next: freeze fit/repair-only next-event prefix extraction and bounded grammar, reproduce membership, keep assessment activity values unavailable to discovery and do not use EOF as a completion label. Group exclusions need reporting alongside any future performance claim.

## Repository checks

All seven offline corpus/resource/preregistration/generated-findings/frontier/site/Markdown-link checks passed (4,982 records and 65 pinned resources); both X610/X611 targeted suites passed, eight tests total. Initial full discovery had five import errors for missing ONNX Runtime/tokenizers. Retried after installing those pinned versions into a disposable target directory: `PYTHONPATH=/tmp/x611deps python3 -m unittest discover -s tests -v` ran 793 tests, OK (2 skipped). The temporary resolver also selected NumPy 2.6.0, so this is not a fully requirements-pinned environment. No paid job was launched.
