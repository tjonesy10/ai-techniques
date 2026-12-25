# X62 — targeted clarification under fixed review budgets

[Protocol](../../docs/slot-clarification-proving-ground.md); registration `240a61e1753f39d2dfc2c260bda672c1434e8000`, frozen implementation `e4c6b54cc746319ffb90f3034a057249f9cca26f`, dev calibration freeze `882d55dc4915fe452f3d5e39c53121c36d871539`. Refit X61 weights matches original digest `1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62` exactly. Only 1,500 source dev examples calibrate the expected-gain bins. Test download after calibration freeze. Public source test starts after index 4,262, excludes the 1,213 previously scanned table identities (four additional rows excluded), and retains first 4,000 eligible through raw index 11,277, 1,751 new tables. Verified no overlap against all 17,984 train and 2,630 validation tables. Original source scope filter no WHERE or one grounded equality; no query permission or full text-to-SQL claim.

| Policy | Asks | Exact /4,000 | Answer match | Net exact gain | Incorrect remaining | SELECT / AGG / WHERE asks |
|---|---:|---:|---:|---:|---:|---|
| unreviewed | 0 | 3166 | 3419 | 0 | 834 | 0 / 0 / 0 |
| random/25 | 1000 | 3222 | 3457 | 56 | 778 | 334 / 329 / 337 |
| raw/25 | 1000 | 3535 | 3705 | 369 | 465 | 519 / 317 / 164 |
| select/25 | 1000 | 3450 | 3711 | 284 | 550 | 1000 / 0 / 0 |
| cal-fixed/25 | 1000 | 3525 | 3706 | 359 | 475 | 543 / 287 / 170 |
| cal-cascade/25 | 1000 | 3539 | 3720 | 373 | 461 | 525 / 249 / 226 |
| random/50 | 2000 | 3277 | 3497 | 111 | 723 | 666 / 646 / 688 |
| raw/50 | 2000 | 3692 | 3796 | 526 | 308 | 669 / 1008 / 323 |
| select/50 | 2000 | 3484 | 3744 | 318 | 516 | 2000 / 0 / 0 |
| cal-fixed/50 | 2000 | 3696 | 3800 | 530 | 304 | 803 / 999 / 198 |
| cal-cascade/50 | 2000 | 3709 | 3808 | 543 | 291 | 781 / 993 / 226 |

**Interpretation:** simple minimum-margin clarification captures most available gain. With 1,000 idealized asks (25% of tasks), raw margin repairs 369 queries, calibrated fixed 359, calibrated cascade 373 (4 more than raw), random 56. With 2,000 asks, raw repairs 526 and cascade 543 (17 more), random 111. Calibrated-cascade 3,709/4,000 (92.725%) versus unreviewed 3,166/4,000 (79.15%), but 291 queries remain logically wrong. No regression in exact logical correctness in these arms; some corrected slots cause type-invalid proposals (e.g., wrong remaining aggregate/column combination), so accepted counts can fall. Answer agreement is not correctness; cascade50 still has 99 result-matching wrong queries, 3 invalid and 288 accepted wrong. Table shows all wrong, including invalid holds. The hindsight upper ceiling for fixed one-slot repairs is 736, i.e. all singly wrong cases if known and budget allows; 98 initially wrong cases contain multiple errors.

**Review cost boundary:** one modeled question returns a perfect source label among schema-grounded candidates; no human answered anything. Actual human ambiguity, ability to parse a technical slot, differently priced questions, delays and feedback errors remain unknown. Benefit per question for cascade is .373 at 25% and .2715 at 50%, but not minutes saved. Complexity over raw margin has a small gain here; use the simple method as strong baseline. The original X61 test slice was not reused for calibration or outcome measurement. No autonomous query release or real user data. Do not treat the oracle as an available tool.

CPU refit/calibration 5.353s (model fit 0.719s); fresh preprocessing 2.458s, slot scoring 0.655s, all allocation 0.125s, all counterfactual execution and metrics 0.211s. Independent audit 6.420s: 20,000 typed counterfactuals against SQLite, 44,000 policy decisions; eight corrupted controls rejected. Restored report byte-identical and independently audited again.

## Reproduce

Use X61 download instructions in [run README](../X61-heldout-001/README.md), pinned train+validation hashes and same Python/sklearn. Run `python3 -m benchmarks.wikisql.clarify fit` before downloading test. Then:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m benchmarks.wikisql.clarify /tmp/x62-report.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m benchmarks.wikisql.verify_clarify /tmp/x62-report.json /tmp/x62-audit.json
cat runs/X62-heldout-001/report.part*.gz.b64 | base64 -d | gzip -d > /tmp/x62-original.json
sha256sum /tmp/x62-original.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m benchmarks.wikisql.verify_clarify /tmp/x62-original.json /tmp/x62-original-audit.json
```

Original report SHA-256 `935a1c370b3a6a218ab7a22d759b4928300f225a4f7fea1564f5a563b25cb390`. Only source row indices, hashes, predictions, calibration counts and allocation records are committed, not original question/table text or model weights. Next: scope detector on unsupported questions (fresh source rows or different benchmark), explicit versioned schema/authorization and actual bounded human-feedback protocol. Do not optimize further on this test.
