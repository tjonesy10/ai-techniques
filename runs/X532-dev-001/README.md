# X532 — candidate-only falsification after clarification

[Preregistered protocol](../../docs/regex-falsification-protocol.md) was published before measurement (commit 992669da114130c60f0e250a7de3a49f7f694cb0). Source: pinned MIT NL-RX repository `nicholaslocascio/deep-regex@096490db7f4b0394fbb46b914cb35a0aa1cba29c`; data only, no upstream code executed. X528 partition is revalidated. Next 72 independent semantic classes [192:264], two text views, 130 classes still unused.

| View/policy | Correct singleton | Wrong singleton | Empty | Questions |
|---|---:|---:|---:|---:|
| Human / pair only | 43 | 29 | 0 | 156 |
| Human / uniform | 43 | 21 | 8 | 415 |
| Human / boundary | 43 | 12 | 17 | 389 |
| Generated / pair only | 59 | 13 | 0 | 146 |
| Generated / uniform | 59 | 11 | 2 | 428 |
| Generated / boundary | 59 | 8 | 5 | 418 |

Boundary challenges caught 22/42 false singletons (52.4%) without removing any of 102 correct singletons; uniform caught 10/42. The boundary arm used 807 total labels vs uniform 843 and pair-only 302. All six frozen gates and both view-specific adoption criteria passed. Adopt boundary challenges as an optional narrowing/falsification strategy **only** within this bounded offline setting; the 20 still-wrong singletons make autonomous release unjustified. More labels are expensive in real user time: no actual people answered these questions, no model generated the proposals and no real authority was established. Passing six examples cannot prove semantic equivalence outside the candidate family.

900 pair products, 567 reference products, 877 short pair checks, 447 short reference checks, 1,348 oracle labels across shared histories and challenges, 1,308 short oracle checks; 94 wrong-singleton witnesses across all three arms. Zero discrepancies, budget or history violations. Reverse receipts identical, four controls pass. Reference regex membership is exact for admitted printable ASCII grammar; it does not resolve ambiguous NL intent.

Full CPU 68.96s, wall 69.01s (45.41s partition +10.82s proposal; evaluations 10.69s/2.03s). Shared balanced selection and labeling 0.0116/0.0091 CPU s; additional boundary 0.0679/0.0610, uniform 0.1504/0.1259. First/reverse family preparation contains cache effects. Count entire labeling burden; do not infer human review cost, actual watts or general model capability.

Reproduce:
```sh
timeout 360 python3 -m tools.x532_regex_falsification <pinned-source-root> runs/X532-dev-001/result.json
python3 -m unittest discover -s tests -p test_regex_falsification.py -v
```

Next: independent source-only generation of diverse semantic hypotheses after rejection, versus a clarification/free-text repair baseline, keeping budget fixed. Route rejection to an explicit typed unresolved state, not automatic approval. Genuine model transfer requires pinned runtime/checkpoints and independent semantic tests; preserve untouched classes.

Repository verification: 594 tests run (593 passed, one skipped); corpus (4,568 records), 61 pinned resources, preregistrations, findings, frontier, static site, Markdown links and diff whitespace all passed.
