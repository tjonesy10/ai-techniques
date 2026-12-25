# X63 external scope admission

Registered 72b9c925ca27eac8a6180b8e3f2d1f8496e313ae; code, classifier digest and dev thresholds frozen at ec1432d62ca45559e66972b621d76eacf19a9573 before downloading official test. CPU only; no energy or human effort measurement.

| Admission policy | Supported admitted / 2522 | Unsupported admitted / 2077 | Exact proposals | Wrong admitted |
|---|---:|---:|---:|---:|
| Always | 2522 | 2077 | 1987 | 2612 |
| Rule | 2336 | 108 | 1879 | 565 |
| Text-only | 1790 | 294 | 1388 | 696 |
| Hybrid | 2401 | 193 | 1905 | 689 |
| Slot margin | 1717 | 347 | 1547 | 517 |

The hybrid alone met the preregistered dev gate (96.54% known coverage, 91.54% unsupported rejection); on test it achieved 95.20% coverage, 90.71% rejection. The fixed heuristic achieved 92.62% coverage, 94.80% rejection, with 124 fewer wrong admissions at the cost of 26 exact proposals. It is the simpler safety-leaning option, but neither gate verifies the meaning of accepted queries. The hybrid admitted 128/162 inequality queries; the rule admitted 65, and all 10 ungrounded queries. Do not use either for autonomous release. The test is the remaining source index window after X61/X62, not a random sample; unsupported proportion is 45.16%, vs 13.4% dev. No generalization beyond this benchmark.

## Reproduce

In a scratch directory with Python 3.12.16, sklearn 1.8.0, pyarrow 25.0.1 and numpy 2.3.5, copy model.py, scope.py, verify_scope.py from benchmarks/wikisql. Fetch official parquet train/validation from Salesforce/wikisql Hugging Face revision 6710d0435e1f8a8b16ecaef991ab6b3dc6108f76 (default/wikisql-{train,validation,test}.parquet). Verify hashes in frozen-calibration.json. Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scope.py train`. Confirm frozen.pkl digest 6bc46a845d03e10713089a74e632de9ac885ecfd4830dc408f73bed48941568a, then fetch test parquet SHA a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e. Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 scope.py evaluate` then `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 verify_scope.py`. Fit/calibration 15.353 s; test prep 4.177 s, all policy scoring 1.055 s, audit 8.532 s. Combined serialized bundle 1761065 bytes, not committed. Timings combine shared workloads and do not establish individual policy speedups. Table hashes, indices, slots and score receipts only, no source questions/cells or model weights in Git.

Archive: concatenate report.part*.gz.b64 in lexicographic order, base64 decode then gzip decompress. SHA256 a18d31b71b8a59971913d8315e7f4aa4e6ba5c6dad6897e1bf8a1a50a46e2bb8. Restore to report.json; verifier checks frozen model, source labels, thresholds, all 22,995 decisions and typed SQLite answers; eight intentional corrupted receipts rejected. Shared input-only parser; checker independently replays source label and policy decisions, not a second natural-language interpreter. No source annotation was used in classifier inputs. Next: explicit query contract for approval, or broaden typed specialist grammar without relying on a learned scope detector.
