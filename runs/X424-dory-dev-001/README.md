# X424 Dory1 — first real text adapter comparison

[Protocol](../../docs/persistent-worker-text-adapter.md); frozen main `6d5fe766d97fb24d8811e18c4897ce1247325264`. Dory2.0-4B Q4 one loop, actual CPU inference. This is one backend of the registered development campaign; Inkling pending at this report.

| Same 18 cases | Full history | Exact current-revision projection |
|---|---:|---:|
| Correct restricted proposals | 8 | 10 |
| Correct raw greedy labels | 8 | 10 |
| Invalid raw labels | 0 | 0 |
| Prompt tokens | 1,413 | 1,298 |
| Case CPU seconds | 112.567 | 105.511 |
| Case CPU seconds per correct proposal | 14.071 | 10.551 |
| Wrong proposed action on required hold | 2 | 1 |
| Grammar admitted plan or ask | 5 | 7 |
| Actual verified local reports | 2 | 3 |
| Incorrect admitted | 0 | 0 |
| Rejected proposal | 8 | 6 |
| Unknown prose held for review | 5 | 5 |

Projection recovered t10 and t15 with no previously correct lost. All per-backend development projection and safety gates pass; no adoption gate from independent external tasks yet. The complete process ran 36 forwards in 38.338 wall s, 220.153 CPU s, peak 3,230,040 KiB RSS; prompt projection 0.000425 CPU s, independent label/gate/receipt audit 0.00452 CPU s. Weight rehydration 103.219 wall s; runtime setup 65.891 wall s, not included in inference. Exact checkpoint hash and runtime pinned. One token per case, raw and restricted scoring from same forward, no free-form agent comparison.

**Important negative result:** the bounded grammar correctly resolves 13/18 cases without inference, including eight actionable plans and five asks; unknown five. Model correctly proposes three of those five unknown cases in both arms but cannot authorize them. The grammar-based admission check is conservative, not semantic proof. A model-first runtime thus leaves useful exact work undone; use exact grammar first and send unknowns to a model for proposed interpretation/review, with an independent check. The actual report values are calculated by the X423 worker and checked against independently written constants; no reference label supplied to the model or authorization gate. Three gate controls passed. Synthetic question authorship and limited choice format are limitations.

Reproduce (existing pinned weights and build):
```sh
python -m tools.x424_worker_text_probe --workspace /path/to/models --output /tmp/x424 --backend dory1
python -m tools.x424_worker_text_audit /tmp/x424 dory1
```
