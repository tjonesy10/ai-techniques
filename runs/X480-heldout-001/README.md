# X480: shared recurrent text program execution

[Frozen protocol](../../docs/wsp-recurrent-text-protocol.md). Reconstructed X479's demonstration-induced programs, not a new induction score. [Microsoft PROSE](https://github.com/microsoft/prose-benchmarks/tree/8e3349ae8575c2615926b76170b287b6dddb5a73), selected synthetic Transformation.Text examples under CC BY-SA 4.0, copyright Microsoft 2018. Re-created and independently audited the original X479 digest. No source examples, fitted programs, per-row transcripts or outputs redistributed.

One shared recurrent boundary scan runs 129 steps per row in both directions, with program-specific selectors, ordinal and literal banks. Host encoder sees raw ASCII characters and field presence; no regex or precomputed span endpoints enter the numerical forward. Tensor contractions and gated position/case readout assemble outputs. Shared FP32/FP16 symbol embedding 5,160/2,580 bytes, per-program bank 2,529/1,265 bytes (including one admission byte). This is a programmed tensor specialist with shared recurrence, not a looped transformer or edited language model. No training.

| Cohort | Banks | Program-row checks / precision | Exact / precision | Held / precision | Out-of-scope non-null |
|---|---:|---:|---:|---:|---:|
| X479 source replay | 138 | 4,164 | 4,164 | 20 | 16 |
| Fresh authored probes | 33 | 921 | 921 | 350 | 36 |

All 5,085 program-row outputs and four boundary lanes each match an independent character-run scanner in both precisions (10,170 output and 40,680 lane-state checks). Counts include null/empty/missing/invalid cases and explicit Unicode holds. The scanner and exact regex baseline agree across all rows. 655,965 recurrence row-steps per precision; each step evaluates both scan directions. Five actual parameter-bank corruptions detected at each precision and repeated on both cohorts (20 mutation runs, not 20 distinct faults). Both receipt files repeat byte-identically.

## Execution correctness is not skill correctness

Rebinding 19 original tasks and 524 untouched benchmark rows to source and the published X479 per-policy programs yields:

| Policy | Correct | Wrong | Held | Exact tasks |
|---|---:|---:|---:|---:|
| Single | 514 | 0 | 10 | 13/19 |
| Composed | 517 | 1 | 6 | 15/19 |
| Agreement | 515 | 1 | 8 | 14/19 |

Both precisions identical; two additional holds per policy due to predeclared ASCII-only scope. No improvement over X479: the known wrong FilePath proposal still executes exactly. Independent execution validation cannot identify the intended skill. Consensus remains insufficient as correctness evidence. Fresh probes validate typed execution across lengths/columns/character families, not unseen natural-language intent or new induction performance.

## Costs and decision

| Cohort | Total CPU main/repeat | Exact scoped interpreter | FP32 forward/decode | FP16 forward/decode | Main peak RSS |
|---|---:|---:|---:|---:|---:|
| Source | 14.035 / 12.138 s | 0.0372 s | 3.217 s | 6.424 s | 34,812 KiB |
| Fresh | 2.095 / 1.889 s | 0.0154 s | 0.686 s | 1.348 s | 27,996 KiB |

Source shared encoding 0.0206 s, FP32/FP16 bank construction 0.0108/0.0159 s. Adding encoding and bank construction, FP32 ~87x and FP16 ~174x exact execution CPU (repeat also clearly slower); shared synthesis/IO/bookkeeping residual included in full run, not attributed to neural acceleration. Fresh repeat exact CPU clock fell below measurement resolution; do not form a ratio from zero. Primary independent audits 0.300/0.252 s; extra source identity rebind 0.129 s. Original X479 reconstruction and audit separately cost 3.750 and 0.233 s. No measured power or GPU throughput. FP16 halves parameter bytes but slows this NumPy CPU path.

All six preregistered functional and accounting gates pass; no economic adoption. Prefer the scoped exact interpreter. The meaningful next step is **revision-aware skill acquisition**: use a genuinely distinct, eligible synthetic source cohort beyond X479, choose counterexamples based on competing fitted programs before seeing query labels, simulate limited user corrections with source outputs, evaluate against random/cheap/complete-label controls on untouched rows, and invalidate old program banks on conflicting observations. A durable typed skill registry should keep exact evidence and versioned bank digests; only use recurrent kernels if they demonstrate an integration benefit rather than replace reliable code. Avoid retuning on this source test.

## Reproduce

All receipts are transient source-derived data. Keep them local. See [score.json](score.json) for aggregate counts, timings, digests and gates.

```sh
git clone --no-checkout https://github.com/microsoft/prose-benchmarks.git /tmp/prose480
git -C /tmp/prose480 checkout --detach 8e3349ae8575c2615926b76170b287b6dddb5a73
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 120; python3 tools/x479_pbe.py /tmp/prose480 test /tmp/x480-prior.json)
python3 tools/audit_x479_pbe.py /tmp/prose480 test /tmp/x480-prior.json
for c in test fresh; do
  (ulimit -t 120; python3 tools/x480_text.py /tmp/prose480 "$c" "/tmp/x480-$c.json")
  python3 tools/x480_text.py /tmp/prose480 audit "/tmp/x480-$c.json"
  (ulimit -t 120; python3 tools/x480_text.py /tmp/prose480 "$c" "/tmp/x480-$c-repeat.json")
  cmp "/tmp/x480-$c.json" "/tmp/x480-$c-repeat.json"
done
python3 tools/x480_text.py /tmp/prose480 source-audit /tmp/x480-test.json --prior /tmp/x480-prior.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

48 targeted WSP regressions passed. Source acquisition excluded from CPU timings, no upstream executable code invoked.
