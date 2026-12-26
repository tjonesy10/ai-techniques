# X210: full-census weight-only quantization fails quality and time gates

**3/5 preregistered gates.** All 1,873 W4 output vectors are bit-identical across lexical and global length sorting and both repeats. Current FP32 global repeats also exact. W4 retains 1,716/1,873 (91.62%) FP32 stance+gate decisions, but loses 10 of 339 labeled top3 stance decisions (2.95 percentage points), seven strict accepts and five end-to-end gated positives. A smaller graph does not establish lower cost per correct outcome.

| Model/schedule | Worker wall s, two repeats | Peak RSS KiB, two repeats | Known top3 correct | Strict accepted | E2E gated complete positives |
|---|---:|---:|---:|---:|---:|
| FP32 global | 106.84 / 85.21 | 733,652 / 852,284 | 188/339 | 25/39 | 22/188 |
| W4 lexical | 155.88 / 166.57 | 567,284 / 568,472 | 178/339 | 18/28 | 17/188 |
| W4 global | 93.35 / 92.00 | 516,556 / 518,292 | 178/339 | 18/28 | 17/188 |

W4 global sorts away 40.30% padding, saving 40.11%/44.77% wall vs W4 lexical. Against the bracketed contemporary FP32 global comparison, W4 is 12.63% faster first and 7.96% slower second, so the no-time-penalty gate fails. It uses 181,347,599 B vs 328,649,957 B model bytes (44.82% smaller) and lower worker RSS in both global comparisons. Strict accepted per worker second W4 0.193/0.196 vs FP32 0.234/0.293; both worse. Strict precision roughly unchanged (64.29% vs 64.10%) but recall declines. Uncited confident proposals 21 vs 28, unjudged; neither model can independently authorize release. No energy, price, or general quality estimate.

Correspondence: 157 stance/gate discrepancies (108 stance flips, 49 gate flips, in this result disjoint); 1,873 changed logits with maximum absolute delta 2.291260. FP32 comparison is a numerical reference, not truth. Source labels are reused SciFact public dev, no fresh quality split, no fitting. Restore after ephemeral cloud reset rebuilt the identical weight graph (1.303s, 810,152 KiB) and X196 receipt (1.939s, 223,304 KiB); download/install time not measured. Six sequential fresh processes, CPU runtime versions and model hash fixed. Audit independently reconstructed all 1,873 source inputs and checked 11,238 row receipts/1,410 batches, six corruptions rejected. All same-precision repeats exact; audit 7.21s.

## Reproduce

Registered [protocol](../../docs/weight-only-full-schedule-protocol.md), [source pins](source-manifest.json), [audit](audit.json), [restore/build](restore-build.json). Registration commit 1ef0a4f7404839ae0aab6d56ea5b298e376a4809; implementation e1c8850ccca3ba538a0a6ad21da53a01ebe0817d. From repository root:

```bash
bash tools/x210_restore.sh /tmp/x210-restore
root=/tmp/x210-restore
for arm in fp32-global-1 w4-lexical-1 w4-global-1 w4-global-2 w4-lexical-2 fp32-global-2; do
  precision=${arm%%-*}; rest=${arm#*-}; policy=${rest%-*}
  ckpt="$root/fp32/fp32.onnx"
  if [[ "$precision" == w4 ]]; then ckpt="$root/build/weight-only.onnx"; fi
  "$root/venv/bin/python" -m tools.x210_run "$root/scifact" "$root/model" "$root/retrieval" "$root/$arm" "$policy" "$ckpt" "$precision"
done
"$root/venv/bin/python" -m tools.x210_audit "$root/scifact" "$root/model" "$root/retrieval" "$root" "$root/audit.json"
```

**Recommendation:** prefer globally sorted FP32 when this cross-encoder is used as a proposal generator; do not deploy W4 here merely for low-bit compression. Use a disjoint dataset or materially different architecture rather than more thresholds tuned on this reused census. Move to externally authored source-bound long-horizon work (X211).
