# X531 — recurrent execution of source-only language candidate banks

## Verdict

All six [frozen gates](../../docs/regex-recurrent-bank-protocol.md) passed, no economic adoption. The compiler preserves exact prefix states and acceptance for all admitted candidate programs with less dense weight storage, but the vectorized ordinary table is faster and smaller. Exact execution is not evidence that a selected candidate denotes the user's intended language.

Pinned [source](https://github.com/nicholaslocascio/deep-regex/tree/096490db7f4b0394fbb46b914cb35a0aa1cba29c), source file hashes checked by X527, exact X528 partition and X530 proposals reproduced. This is a retrospective execution-mechanics diagnostic, not independent language interpretation. No new heldout classes consumed. No pretrained model inference or training. Shared fixed one-hot transition matrices are recurrent linear weights, not a full Transformer.

## Results

24 fixed banks: 90 valid distinct programs, 24 equivalent aliases removed, no other exclusions. 812 candidate-word pairs per arm, 28,048 real symbol transitions, 104,748 padded prefix states including initial states, maximum word length 128. All predictions match the scalar canonical state trace, raw DFA prefix acceptance and 519 independent Python short fullmatch checks. 90 original/minimized product checks, 93,504 alphabet-map entries, 200,286 numeric matrix columns; no discrepancies. Every arm preserved the one-hot invariant. 24 one-hot transition mutants, 24 terminal verdict flips, 24 prefix mutations detected per replay. Reverse receipts identical.

First traversal (summed across banks, construction and trace execution CPU; table build also charged to numeric arms):

| Arm | Representation bytes | Build + trace CPU (s) |
|---|---:|---:|
| Canonical scalar table | Not separately measured | 0.04416 |
| Indexed ordinary table | 187,982 | 0.02674 |
| Full FP32 weights | 5,394,638 | 0.11937 |
| Full FP16 weights | 2,697,806 | 0.29281 |
| Shared quotient FP32 | 386,770 | 0.12030 |
| Shared quotient FP16 | 196,176 | 0.24455 |

The quotient reduces full dense FP32 storage 92.83% and FP16 92.73% (includes quotient map and accept array). Sum of alphabet sizes across groups 2,304 (including EOS) to 151. Shared groups use identical transition columns at every real state in each candidate and padded identity state. This is a symbolic equivalence quotient, not approximate quantization. Across all four arms, every state trace is exact even in FP16. FP16 CPU is slower and FP32 quotient is ~4.5x and ~6.0x indexed table CPU across first/reverse, including build cost. Those are component comparisons, not entire-service speedups, and the numeric arms include one-hot integrity checks. Temporary gathered weight arrays, input, and full output traces are not included in representation bytes; process peak RSS was 128,188 KiB. Raw source partition 45.25 CPU s, proposal build 10.46 s, family prep 0.71 s; total 58.60 CPU / 58.74 wall s including audits/replay. Test suite overlapped briefly during shared source preparation; dedicated hardware isolation not established. No power readings.

## Reproduce

Freeze was published before the run, commit `90f237c17d71630e1ac6b1cce926d66a0c30eb72`.

```sh
git clone https://github.com/nicholaslocascio/deep-regex.git /tmp/x531-source
git -C /tmp/x531-source checkout 096490db7f4b0394fbb46b914cb35a0aa1cba29c
# Read the pinned data files only; no upstream programs executed.
python3 -m pip install --target /tmp/x531-pinned -r requirements.txt jsonschema==4.26.0
PYTHONPATH=/tmp/x531-pinned OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 timeout 360 python3 -m tools.x531_regex_recurrent_bank /tmp/x531-source runs/X531-dev-001/result.json
PYTHONPATH=/tmp/x531-pinned python3 -m unittest tests.test_regex_recurrent_bank -v
```

[Machine-readable measurements](result.json). Receipt digest `e38583080f1fc465a89bec2fcb3d45e1f97ac584329a5b5dbb37e49dbbb8ac85` both traversal orders. Verification covers bounded printable ASCII, source compiler and tested transition table, not arbitrary regular-expression syntax, floating-point networks, correct interpretation, or production authorization.

## Next

Keep indexed exact table for this job. Neural recurrence may be worth inserting where learned representations and differentiable routing interact with exact operations; this isolated benchmark supplies no such benefit. Use a fresh X528 class cohort for source-only falsification probes after singleton clarification; a classifier or adaptive selector cannot establish candidate-family completeness. Preserve the 202 remaining classes and preregister any new scoring. 
