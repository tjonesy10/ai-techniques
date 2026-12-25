# X57 development run: typed portfolio

Registered protocol: [X57](../../docs/typed-portfolio-proving-ground.md), commit `807dbfe356bb900980d9b56840b246e969e65d0d`. Frozen implementation and audit: `544a93caf3731cd4e98d9ad71d14eb56e2ad1a4c`. Python 3.12.16, local CPU/SQLite; two authored mixes, three policies, 216 task-policy outcomes.

| Mix | Policy | Valid releases | Invalid releases | Charged credits | Cheap / exact admitted |
|---|---|---:|---:|---:|---:|
| 57 easy-heavy | receipt-only | 22 | 14 | 72 | 36 / 0 |
| 57 | exact checked | 20 | 0 | 120 | 0 / 24 |
| 57 | cascade checked | 30 | 0 | 112 | 36 / 8 |
| 58 hard-heavy | receipt-only | 7 | 29 | 72 | 36 / 0 |
| 58 | exact checked | 20 | 0 | 120 | 0 / 24 |
| 58 | cascade checked | 19 | 0 | 120 | 25 / 14 |

Invalid release includes semantic errors and releases after goal rotation (overlapping categories); receipt-only produced 36 wrong answers and 12 revoked releases, 43 union. Checked policies produced neither. All policies respected root and team credits. In mix 57, checked cheap-first obtains 10 more valid results at 8 fewer modeled credits than direct exact; in mix 58 one fewer at the same credit cap. Escalation has a cost; a universal cheap-first policy is not justified. 0.208 s evaluator elapsed includes all policies and DB work. Three new and five X56 regression unit tests passed. Seven mutated audit controls rejected; the initial audit failed because the task-level replay assertion was incorrectly applied to a rejected cheap stage before a successful exact fallback. Corrected only the audit's replay placement, then re-audited the original unopened-for-tuning report; no solver/evaluation changes or rerun.

Reproduction from repository root:
```sh
PYTHONPATH=. python3 tests/test_compute_credit.py
PYTHONPATH=. python3 tests/test_typed_portfolio.py
PYTHONPATH=. python3 benchmarks/typed_portfolio/evaluate.py /tmp/x57-report.json
PYTHONPATH=. python3 benchmarks/typed_portfolio/verify.py /tmp/x57-report.json
base64 -d runs/X57-dev-001/report.json.gz.b64 | gzip -d > /tmp/x57-stored.json
sha256sum /tmp/x57-stored.json
PYTHONPATH=. python3 benchmarks/typed_portfolio/verify.py /tmp/x57-stored.json
```
Stored report SHA-256: `893b61bb326e5369a27856da1ac5f06534ad93c130a9e29dc29f14d0220e7071`. Timings vary on rerun. No model inference, actual token/currency cost, external effects, proof of optimality, authentication, or measured energy. Goal rotations after first receipt only; no same-task concurrency. Inputs are tiny satisfiable authored examples; exact solver and verification paths are single-process trusted code. Fixed credit quotes include modeled checking allowance, not measured computational limits. Next: real learned proposer recording a candidate certificate, a workload-difficulty router calibrated before new test, and independently bounded actual per-adapter resource metrics.
