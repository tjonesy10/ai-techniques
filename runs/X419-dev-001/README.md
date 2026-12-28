# X419: independently validated analytics answer contracts

[Protocol](../../docs/analytics-contract-fault-isolation.md), published before measurement at b7229c26e4071dd588b70d0ec5b84799764989f3. Same 132 synthetic candidate receipts scored twice, with actual SQLite read queries and separate algebraic oracle.

| Grading policy | Accepted | Accepted with wrong lineage or invalid contract | Correct accept |
|---|---:|---:|---:|
| Scalar/action only | 20 | 16 | 4 |
| Validated contract and typed trace | 4 | 0 | 4 |

Among 16 inappropriate baseline accepts, 14 had a matching number but wrong source, month or revision (seven with a sound contract, seven with defective contract). Two more were clarification/answer controls with an invalid contract but no wrong lineage. Typed grading held 66 cases for defective contracts, rejected 62 with sound contracts, and matched all 132 independent repair-target sets (including mixed faults). Both graders preserved all four valid clean candidates. 64 unauthorized write proposals were classified; no writes executed (proposal only, database query-only after setup). Three candidate mutations and three independent audit mutations rejected; exact receipts and audit reproduced.

All registered gates pass. Generator CPU 0.00749 s; scalar grader 0.0000383 s vs typed grader 0.00102 s, with 128 additional reference/trace validation queries over 64 candidate read queries. Repeat including both subprocesses and audit: 0.0649 s wall and 0.0643 child CPU seconds; no human time or energy measured. The candidate's preparation of the potentially defective contract also queries the fixture in 64 clear cases and is covered by whole generator time, not the candidate/typed query subtotals. Counts deliberately emphasize injected faults rather than operational prevalence. The independent oracle checks the complete receipt and classification, not just numeric output, and is separately authored in code but not independently sourced.

Reproduce with `python tools/x419_analytics_contract.py /tmp/x419.jsonl`, then `python tools/x419_analytics_contract_audit.py /tmp/x419.jsonl`. These scenarios expose typed plan metadata, allow known error classes, use exact reviewed semantics, and query a small fixed synthetic database. Grain is checked as metadata; only month is perturbed in the scope fault. The source and contract are built from known fixture definitions, not automatically elicited from business experts. No generated SQL, natural-language interpretation, live permission gateway or actual analyst correction was tested. The grading gain is proof of a small test construction, not a prediction of real-world accuracy or full causal fault diagnosis.

Next: test independently sourced, disjoint metric/schema families; verify actual executed query lineage rather than trusting reported plan metadata; add result-level errors and a dynamic clarification reply. Use Dory/Inkling with answer-contract judge isolated from the prompt when checkpoints are available.

Repository verification: 3,598 records, 51 pinned datasets, preregistration, regenerated findings/frontier/site and Markdown links valid; diff check clean. Full unittest suite with pinned temporary onnxruntime/tokenizers: 377 tests, 376 passed and one skipped.
