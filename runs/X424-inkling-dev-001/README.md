# X424 Inkling3 — real text adapter comparison

[Frozen protocol](../../docs/persistent-worker-text-adapter.md), main `6d5fe766d97fb24d8811e18c4897ce1247325264`. Inkling 2 Mini IQ1_S three loops, actual CPU inference, same 18 development histories and choices as Dory.

| Metric | Full history | Exact projection |
|---|---:|---:|
| Correct restricted proposals | 11 | 15 |
| Correct raw labels | 11 | 15 |
| Invalid raw labels | 0 | 0 |
| Prompt tokens | 1468 | 1353 |
| Case CPU seconds | 506.385 | 455.673 |
| Wrong action on hold | 3 | 3 |
| Admitted proposal | 7 | 11 |
| Actual verified reports | 4 | 8 |
| Incorrect admitted | 0 | 0 |
| Rejected | 6 | 2 |
| Unknown, review | 5 | 5 |
| CPU seconds per correct | 46.035 | 30.378 |

Inkling full 11/18 versus projected 15/18; 5 gains/1 regressions; projection gate failed; zero incorrect admits; grammar alone 13/18; independent external transfer not tested. Gained t10, t11, t12, t15, t16; lost t13. Three independent gate controls passed. Complete process: 166.341 wall s, 964.987 CPU s, peak 7,788,044 KiB. Setup separately: 222.965 s download, 98.604 s build. Prompt projection 0.005326 CPU s; audit 0.012277 CPU s.

Dory previously improved 8 to 10 correct without regressions (see [Dory run](../X424-dory-dev-001/README.md)). Grammar alone supplies 13 correct, with five unknowns. Neither model is an authority for unknown paraphrases. Neither comparison establishes performance on independent external tasks or long-form agent work.

Reproduce:
```sh
python -m tools.x424_worker_text_probe --workspace /path/to/models --output /tmp/x424 --backend inkling3
python -m tools.x424_worker_text_audit /tmp/x424 inkling3
```
