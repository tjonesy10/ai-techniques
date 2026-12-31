# X565: fitted head coordinate revision compilation

[Preregistered protocol](../../docs/affine-head-revision-protocol.md),
published before measurement. Real fitted Dory heads retained from X494;
four synthetic reversible coordinate contracts. No new model forward
passes, labels, or authentic embedding schema change. This isolates known
affine migration, not model learning or general semantic transfer.

Both paths agreed with the independent exact integer reference for 2,048
regular and 128 diagnostic inputs per replay. Maximum absolute score error
3.9854e-15; all 2,176 decisions released correctly relative to the fitted
reference, no release mismatch. Reversed case and arm order yielded
identical complete receipts. Unadapted stale head disagreed on 455 of
2,176 cases. All 80 invalid contract/input controls held per replay.
Six integrity gates pass. The diagnostic coordinate adjustment reached
a minimum absolute margin 0.00597, so these cases do **not** empirically
stress the 1e-8 ambiguity boundary; no universal numerical guarantee.

| CPU seconds, same 2,176 outputs | Forward | Reverse |
|---|---:|---:|
| Explicit conversion + frozen dot | 0.064567 | 0.065196 |
| Compile conversion into weights + dot | 0.045302 | 0.046865 |
| Fused decrease | 29.84% | 28.12% |
| Explicit construction portion | 0.004374 | 0.003908 |
| Fused construction portion | 0.005291 | 0.005414 |

The frozen 20% **head-path** economic gate passes in both replays.
CPU includes source head loads, pin checks, contract and transform
construction, mapping verification, input validation, evaluation and
receipt collection. Shared synthetic data generation and negative-control
setup took 2.785/2.603 s; independent audit 4.153 s. Whole process peak RSS
86,376/86,380 KiB includes both arms and shared input bank; no isolated
per-arm RSS. The adapter is mathematically equivalent to preprocessing;
nothing here establishes an accuracy gain, new knowledge, worker-level
speed benefit, total model cost reduction, or production authority.
CPU differences are millisecond-scale and not hardware-general. If a real
feature revision is confirmed externally, qualify its transform, exact
score boundary and total worker cost before adopting it. Prefer normal
preprocessing if a genuine compatible revision cannot be established.

Reproduce on CPU with NumPy 2.3.5, Python 3.12.16, one BLAS thread:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x565_affine.py forward /tmp/x565-forward.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x565_affine.py reverse /tmp/x565-reverse.json
python3 tools/audit_x565.py /tmp/x565-forward.json /tmp/x565-reverse.json
python3 -m unittest discover -s tests -p 'test_x565_affine.py'
```

Raw replay receipts are compressed. The independent verifier regenerates
the regular inputs with standard-library RNG and computes the complete
legacy score as a rational number using original coefficient bytes,
without the fused weights or NumPy dot. Diagnostics are saved verbatim.
The recorded source fixture identifies allowed head and current revision;
a caller-created checksum is not authority. No paid compute or power.

Repository verification: targeted tests 3/3. Initial full-suite attempt
omitted pinned optional test dependencies and ran before derived findings
were regenerated (five import errors, one stale-findings failure).
Regenerated derived artifacts, installed existing pinned requirements in
an isolated temporary directory, and reran: **679 tests, 678 passed,
one skipped**. Corpus 4,696 records; 61 pinned dataset resources;
preregistration, derived findings/frontier/site, internal links and diff
checks passed.
