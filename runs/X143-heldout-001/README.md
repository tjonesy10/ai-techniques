# X143: Persistent KV precision does not ensure lower process RAM

**Negative whole-process gate, positive storage and text-agreement checks.** Actual frozen SmolLM2-135M-Instruct, CPU, FP32 backbone, three fresh processes per arm (prefix 128/512/1024). Six previously unseen pinned LongMemEval-S histories x 3 lengths x 4 teacher-forced continuation tokens = 72 positions; 12 synthetic exact digit questions. Same prompts and weights. BF16 and per-token/head signed INT8 with FP32 scale are retained as actual compressed tensors and reconstructed to FP32 for each decode; not a native low-bit attention kernel.

| Metric | FP32 | BF16 | INT8 |
| --- | ---: | ---: | ---: |
| Retained cache at 1024 prefix | 47,139,840 B | 23,569,920 B | 12,521,520 B |
| Payload savings | — | 50.0% | 73.44% |
| Text PPL | 4.23979 | 4.23419 | 4.24672 |
| Top-token agreement | — | 72/72 | 72/72 |
| Synthetic exact recall | 0/12 | 0/12 | 0/12 |
| Median stored-case RSS | 1,012,632 KiB | 1,012,656 KiB | 992,856 KiB |
| Max process peak RSS | 1,238,768 KiB | 1,237,572 KiB | 1,260,560 KiB |
| Scoring wall across lengths | 39.07 s | 38.93 s | 34.43 s |

INT8 shrank the persistent payload by 73.44% but median stored-case RSS by only 1.95%; peak RSS increased by 1.76%. BF16 median RSS effectively unchanged. Repeat has identical non-time receipts at all nine mode-length pairs, with INT8 peak 1,242,812 KiB versus FP32 1,237,296 KiB (again higher); INT8 median RSS reduction 1.76%; scoring times 39.78/39.09/42.46 s. This noisy wall difference is not a speedup claim. Timing and memory include the FP32 checkpoint, allocation and reconstruction. Tokenization/source preparation 9.24 s, peak 2,873,744 KiB; failed tokenizer preflight documented in [preflight](preflight.md). Audit and preflight elapsed time included in run duration, separately timed CPU/resource costs unavailable. See [summary](summary.json) for measurements.

Four of five evaluable gates pass for both formats: payload, PPL, top1, wall. RSS fails. The exact-recall gate is unresolved because baseline scores below required 6/12. No claim that the compression preserves long-context recall competence. The next useful test is a real compressed attention scoring mechanism and larger or stronger baseline; [X144](../../docs/fast-qjl-protocol.md) independently tests the Fast QJL estimator, not full inference.

## Reproduce

[Protocol](../../docs/kv-precision-ram-protocol.md), [preregistration](preregistration.json). Pinned X106 checkpoint, X113 LongMemEval-S asset and X113/X114/X118/X140/X141 receipt inputs are described in their run documentation. Example local sequence after verifying those source assets:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python -m tools.x143_run prepare SOURCE X113_RECEIPT X114_RECEIPT X118_RECEIPT X140_RECEIPT X141_RECEIPT MODEL CASE_DIR
for mode in fp32 bf16 int8; do
  for length in 128 512 1024; do
    python -m tools.x143_run score MODEL CASE_DIR/cases.json "$mode" "$length" "RESULTS/$mode-$length"
  done
done
python -m tools.x143_audit SOURCE X113_RECEIPT X114_RECEIPT X118_RECEIPT X140_RECEIPT X141_RECEIPT MODEL CASE_DIR/cases.json RESULTS
```

Independent audit reconstructs source cohort, tokenization, digit labels, tensor shape and byte counts, NLL, top-token/digit outcomes and corruption checks. Six injected invalid receipts rejected on each run. No raw source histories republished. No GPU, power, energy or money measurements. Do not infer whole-system savings from nominal bits.
