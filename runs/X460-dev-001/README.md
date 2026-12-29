# X460 — test the assumed state family before admitting a neural specialist

**Six gates pass within the declared family; two false certificates outside it.** Synthetic development only. [Frozen protocol](../../docs/wsp-family-adequacy-protocol.md); freeze `f48090c777f7f23e92c69f163d76e479cd7e9193`. No learned model, neural inference, external tool or power measurement.

## Results

Exact 85,746 accessible canonically numbered table/output assignments (1–4 states) collapse to 57,068 behavior classes, including 1,054 with <=3 states and 56,014 strictly four-state classes. The independent auditor enumerated all 1,048,576 labeled four-state tables and output maps, including unreachable states, and reproduced the exact sorted 127-bit signatures. SHA-256 of packed bytes `c30d54c953ee537b80b5df80787a0a6162254ef55cfe3c8ee3121a23f0c49bb5`.

Truthful declared-family cases (24 <=3, 48 random strict-four, 4 delayed-four). All 76 produced a singleton after initial X459 identification. Thus adaptive identification alone **never checked whether the true family was represented**: each chosen binary split retained a nonempty branch regardless of the observed bit. All 52 larger teachers would have been falsely certified. Challenging rival behavior must precede compilation.

| Extra validation | Correct certify | False certify | Correct reject | Hold | Queries | Symbols |
|---|---:|---:|---:|---:|---:|---:|
| Unchecked |24|52|0|0|0|0|
| Random 4 |0|0|30|46|251|1339|
| Challenger 4 |6|0|52|18|169|835|
| Random 8 |0|0|45|31|408|2195|
| Challenger 8 |23|0|52|1|206|979|
| Shortlex full |24|0|52|0|1110|4031|
| Challenger full |24|0|52|0|209|988|

Every arm shares 770 initial membership queries / 2,055 symbols; no false rejection on the 24 true smaller teachers. Full challenger saves 81.2% validation queries and 75.5% validation symbols relative to shortlex; including initial calls, 47.9% total queries and 50.0% total symbols. Eight queries is a maximum; early stopping changes actual budget. Random eight is a weaker baseline in this cohort, not a universal lower bound. The bank build dominates CPU, so do not claim a local latency improvement.

**Critical out-of-bound control:** the four five-state delayed counters are outside the declaration. Full challenger and exhaustive both reject two, and wrongly certify two. Random eight happened to reject all four. For both falsely certified cases, the shortest mismatch is the four-one word 1111. The full search stops when all <=4 alternatives have been excluded, not when all actual possible machines have been disproved. This is why the formal bound must be independently justified; an observed behavior with more hidden state remains possible. A broader challenge suite can help discover inadequacy but cannot prove a bound on unrestricted black boxes.

## Resource boundary and verification

Primary whole run 1.214 CPU s, 1.216 wall s, 73,436 KiB peak RSS, including 0.850 CPU s build and all policy evaluations and serialization; membership calls are simulated in process. Independent labeled audit 4.262 CPU s, 4.267 wall s, 109,596 KiB peak. Full challenger per-policy CPU 0.0321s vs shortlex 0.0336s on 76 cases (includes initial query selection, excludes shared bank build). No real network or tool cost, no trained model or compiled inference speed claim. Raw receipt SHA-256 `5d5bdf17da39f52c9a4f2cb2be27642b9fa7822e256f1e78a9dcbeda006902e2`; exact repeated compressed receipt equality. Independent audit rederives 560 policy outcomes, the sample selection, shortest witness, query choice, outputs and counts; both intentionally corrupted receipts rejected.

Six frozen gates: exact bank/cohort ✓; no false cert/reject within bound ✓; full challenger 24/24 + 52/52 ✓; eight extra probes beats random coverage and detection ✓; fewer full validation symbols ✓; independent replay and corruptions ✓. Five-state failure recorded, not part of positive family-conditioned claim.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x460_wsp_conformance.py /tmp/x460-repro
python3 tools/audit_x460_wsp_conformance.py /tmp/x460-repro
cmp runs/X460-dev-001/receipts.json.gz /tmp/x460-repro/receipts.json.gz
python3 -m unittest discover -s tests -p test_wsp_conformance.py
```

Next: use the entire expanded bank as the candidate family, recover true four-state behavior after contradicting a three-state candidate, and compare cold identification to reuse of retained evidence; avoid assuming the bound applies to future real tools. Investigate intentional family expansion and bounded counterexample discovery rather than another unconstrained neural execution test.

Repository validation after regenerating derived artifacts: 3,939 records, preregistrations, 55 pinned datasets and internal links valid; 477 tests ran (476 pass, one skipped). An earlier overlapping test run saw stale generated findings; rerun after regeneration passed.
