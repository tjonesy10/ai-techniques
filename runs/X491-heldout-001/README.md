# X491: named single-slot acquisition and recurrent predicate bank

**2/6 frozen gates passed. No adoption.** All 40 actual Dory requests completed, and the finite weight bank passed all numerical checks. Descriptive output names improved supported acquisition from 4/8 to 6/8, but both model arms incorrectly filled all eight missing/conflicting requirements. Reversing named option order reduced correct supported proposals to 4/8. The model cannot authorize compilation without an independent source contract.

| Proposal arm | Supported correct / 8 | Unknown correctly held / 8 | Incorrect supported choices | Exact verifier accepted |
|---|---:|---:|---:|---:|
| Named semantic identifiers | 6 | 0 | 2 | 6 |
| Opaque A/B/H | 4 | 0 | 4 | 4 |
| Named option reversal (supported only) | 4 | n/a | 2 (plus 2 holds) | 4 |
| Strict authored phrase baseline | 8 | 8 | 0 | 8 |

All 16 opaque outputs were A; 3/8 named pairs agreed across option reversal. All JSON outputs were valid. Descriptive labels do not eliminate selection order sensitivity or unsupported inference. The strict literal matcher is deliberately favored by these authored phrases; no claim of language transfer. All 24 opposite/unsupported candidate proposals and 160 malformed decoder controls were rejected; zero wrong compiled programs were accepted. Source identity is explicitly supplied for acceptance; this cannot establish whether the user's actual intent was correctly interpreted absent authoritative source confirmation.

## Weight compilation evidence

Eight bounded predicates, alphabet a,b,c, all 364 strings of length <=5. Actual CPython 3.12.16 builtins as oracle, with separate regular-expression and character-count audit. All 5,824 compiled program/string/precision cases matched the independently computed terminal output and primary typed complete trace in FP32 and FP16; all 16 zeroed output-matrix mutations detected. Total dense tensor storage 40,728 bytes across both precision banks (includes attention positional and MLP tensors, not process overhead). Candidate output is an inert lookup into these preverified modules; not arbitrary model-generated tensor edits. Acceptance only applies on the finite declared domain, and the audit independently recalculates output bits, not every trace tensor.

Timing boundary: model 2,049.384 CPU seconds / 356.409 wall seconds, peak 3,271,044 KiB RSS including load and all 40 attempts. Named completed 986.892 CPU seconds, 1,314 input tokens and 147 generated, opaque 796.597 CPU seconds, 1,250 input tokens and 84 generated, flip 261.621 CPU seconds, 589 input and 70 generated. Named/opaque completed-row CPU per independently accepted supported contract 164.48 / 199.15 seconds, respectively, excluding shared model load, source verification, setup and other arms; not equal-quality end-to-end comparison. Native predicates 0.000694 CPU seconds across all eight truth tables; tensor compilation 0.002328 CPU seconds; numerical forward plus trace check 1.786728 CPU seconds across both precisions. Bank process whole wall 2.117 seconds, CPU 2.105 seconds; RSS not recorded. Literal phrase matcher excludes source confirmation. Exact ordinary Python is decisively cheaper here. Setup repeated previous narrow verified build and checkpoint hash; no setup CPU/RSS or network timing measured. No paid compute or power inference.

## Reproduction and limits

[Protocol](../../docs/wsp-single-slot-semantic-protocol.md) frozen before all new measurements; [official Python standard types](https://docs.python.org/3.12/library/stdtypes.html). Actual source of behavior is local CPython, not an independent human-labeled language dataset. Same pinned Dory fork, model and build scope as [runtime review](../../docs/dory-runtime-review.md). No repeat model trial promised; no tuning on observed outcomes. Named-versus-opaque differs in output token costs and semantic association; not an intervention on model weights. Numerical bank compiles declared finite state transitions, not arbitrary prose.

```sh
python3 tools/x491_prepare.py
PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x491_predicate_bank.py >/tmp/x491-bank.json
python3 tools/x472_run_probe.py 1 runs/X491-heldout-001/inputs.tsv /tmp/x491.tsv 720
python3 tools/x491_score.py /tmp/x491.tsv /tmp/x491-bank.json >/tmp/x491-score.json
python3 tools/audit_x491.py /tmp/x491-bank.json /tmp/x491-score.json
```

Next: stop spending full model runs on arbitrary option formatting. Focus on independently anchored semantic evidence and selective specialists for uncertain inputs, or an external labeled change corpus with source-grounded capabilities. Investigate efficient compiled specialist reuse on tasks where explicit code is not trivially faster, and retain exact code as baseline.
