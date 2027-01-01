# X610 — official XES aggregate shape admitted

Preregistered at [8635293](https://github.com/tjonesy10/ai-techniques/commit/863529332c4ba14d88fc8b4f745e2b14b42fc4bd). [Protocol](../../docs/trace-led-xes-census.md), [aggregate receipt](census.json).

Source: B. F. van Dongen, BPI Challenge 2019, [DOI](https://doi.org/10.4121/uuid:d06aff4b-79f0-45e6-8ec8-e19730c248f1), CC BY 4.0. Official compressed conference archive pinned by X608; compressed and expanded identities both matched, and an Expat streaming pass independently recomputed expanded SHA-256. This is one local parser, not independent semantic grading.

Reproduction:
```sh
python -m unittest discover -s tests -p test_x610_xes_census.py -v
timeout 480s python3 tools/x610_xes_census.py
```

Four synthetic tests passed. Six integrity gates passed: 251,734 unique nonempty traces, 1,595,923 named events, 42 distinct named activities, all timezone-aware timestamps, 76,349 explicitly identified purchasing documents covering every trace. There are 19,365 traces with ties, 233,463 repeated timestamp events and no adjacent timestamp decreases. These are diagnostics; they do not prove a unique causal or temporal ordering. Document-group readiness passed. The temporary archive was removed and only aggregate counts/identity/usage published.

Measured 60.160 s wall, 55.477 CPU s and 62,180 KiB peak RSS. No model inference, training, labels, score rows, power measurements or operational authorization. No activity names, trace/document IDs or timestamp values were published.

Next: preregister document-disjoint chronological cohort construction: derive group bounds without label access, quarantine groups crossing boundaries and freeze exact evaluation membership privately; avoid using same-timestamp ordering as ground truth without independent justification. Split and prediction evaluation remain separate gates.
