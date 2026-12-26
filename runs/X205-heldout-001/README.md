# X205: full-precision length scheduling is exactly stable in this census

**Verdict: all five gates pass.** Sorting by input length reduces wall time 27.03% and 47.16% in two independent full runs and reduces padding 40.30%. All 1,873 FP32 output vectors and individual stance/confidence decisions are bit-exact across schedules and repeats. This qualifies a specific export, CPU runtime and workload, not all FP32 implementations or factual reliability.

[Protocol](../../docs/fp32-full-schedule-protocol.md); preregistration `5a4fb190c45dad930aece150dd865bf09cbe718a`; implementation `2318900c297a676a9157b3ce7f1c379f5285eb4d`. Same source and 1,873 input-pair census as X197/X198, pinned ONNX Runtime1.21.0 CPU 2/1 threads, tokenizer0.21.1, NumPy2.2.6, max256 batch8. Model file 328,649,957 bytes. Four process runs lexical1/global1/global2/lexical2.

| FP32 schedule | Padded tokens | Total s (rep1/rep2) | Peak RSS KiB (rep1/rep2) | Decision flips |
|---|---:|---:|---:|---:|
| lexical | 472,411 | 199.96/177.71 | 740,216/878,796 | 0 |
| global | 282,032 | 145.90/93.91 | 814,160/733,208 | 0 |

All effective token counts 281,216; each schedule has 235 batches. Exact identical full output SHA `31549a27b8036be8fc4a50381e99fd8edea6ed006dab8a559fcbd2a7e217b6ee`, different expected dispatch digests. The model file is fixed, and peak RSS does not monotonically improve with sorting. Timings include preparation, load and hashing, tokenization, packing, inference and receipts; exclude prior retrieval. No watt/energy or dollar claims.

## Cross-precision tradeoff

| Profile | Known top3 stance | Strict accepted precision count | End-to-end complete stance/evidence | End-to-end gated | Distinct decisions differing from same-schedule FP32 |
|---|---:|---:|---:|---:|---:|
| FP32 lexical/global | 188/339 | 25/39 | 56/188 | 22/188 | 0 |
| Historical QUINT8 lexical | 189/339 | 21/34 | 59/188 | 19/188 | 204 |
| Historical QUINT8 global | 194/339 | 24/38 | 56/188 | 21/188 | 189 |

FP32 versus QUINT8 did not uniformly improve annotation-relative quality. Historical QUINT8 global has 6 more known correct stances but 1 fewer strictly accepted correct and 1 fewer gated complete claim than FP32. FP32 strict precision remains only 64.10%; neither model is adequate independent factual authority. Historical QUINT8 files are 82,823,063 bytes, timings much lower, not a contemporaneous speed comparison. Exact stable FP32 is a useful numerical reference only, not a semantic teacher oracle. Sorting is transparent here, not in the dynamic 8-bit profile.

Independent audit checked 7,492 FP32 receipts across 940 batches, 3,746 historical QUINT8 receipts across 470 batches, exact original source/token bindings, dispatch and annotation-relative outcomes; six deliberate corruptions rejected, exact receipts under both repeats. Audit 10.966s. No independently implemented neural network. Next static QDQ diagnostic (X206) and fixed-budget risk-ranked precision fallback replay (X207).

[Audit](audit.json) • [source pins](source-manifest.json) • [lexical first](lexical-1-timing.json) • [global first](global-1-timing.json) • [global repeat](global-2-timing.json) • [lexical repeat](lexical-2-timing.json).

```sh
for item in lexical-1 global-1 global-2 lexical-2; do
  policy=${item%-*}
  python -m tools.x205_run /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x197-local/first "/tmp/x205-local/$item" "$policy" /tmp/x204-model/fp32.onnx || exit 1
done
python -m tools.x205_audit /tmp/scifact /tmp/x197-model /tmp/x204-model/fp32.onnx /tmp/x196-local/first /tmp/x197-local/first /tmp/x198-local /tmp/x205-local /tmp/x205-local/audit.json
```


