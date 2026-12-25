# X56: transactional resource authority

Registered 61f665872abdba2fe770022c3fa7a2be1c3ce504. 18 sequential scenarios ×3 policies, 48 deliberate child-process exits with code 91; 12 forced two-thread shared-budget races ×3 policies. 90 complete snapshots and transitions in report.json. Two team quotas and a root quota, fixed work credits per attempt. SQL transactions are actual, worker SHA-256 tasks actual, credit values synthetic worst-case bounds. Elapsed evaluator 2.666s local CPU (not energy). No external provider.

| Policy | Published | Started credits | Charged credits | Duplicate starts | Root violations | Team violations | Recovered |
|---|---:|---:|---:|---:|---:|---:|---:|
| post | 87 | 214 | 198 | 8 | 20 | 12 | 0 |
| reserve | 63 | 154 | 162 | 8 | 0 | 0 | 0 |
| reconcile | 67 | 154 | 162 | 4 | 0 | 0 | 4 |


**Both atomic reservation policies respected root and team budgets in every outcome.** Postcharge snapshot permitted overspend in 20/30 root and 12/30 team cases. Reservation-reconciliation completed four additional valid jobs versus reservation-only (67 vs 63 total), halved duplicate starts (4 vs 8), same total started upper-bound credits (154) and charged credits (162). In the four receipt-boundary loss scenarios, recovered results raised published jobs 10→14 at the same 14 starts. Eight stranded credits in each reservation policy: four pre-dispatch crashes were conservatively charged; no refund. Failed computation before receipt consumes reservation; if cost cannot be confirmed or bounded, the local mechanism cannot promise a budget. No credit for postcharge's extra jobs when it violated resource constraints.

Independent oracle reconstructed every sequential transition and receipt from fixed job registry using separate code, audited each concurrent winner with either lock order, verified digest and all totals, and rejected seven corruptions. 162 immutable binding mutations exercised across 54 sequential scenarios. Five module unit tests pass. No same-job overlap, cancellation/revocation, untrusted workers, external receipt auth, variable/approximate cost, actual API spending or hardware power tested. The protocol deliberately uses cooperative local worker and trusted bounds.

Reproduce from repo root: `python3 benchmarks/compute_credit/evaluate.py /tmp/x56-report.json`, `python3 benchmarks/compute_credit/verify.py /tmp/x56-report.json`, `python3 -m unittest discover -s tests -p test_compute_credit.py -v`. Concurrent winner may differ between runs; audit exact budget and hash invariants, not fixed winner. Next compose with source-bound memory/planning/verification and multiple worker types; extend to admitted quotes with bounded units and authoritative external reconciliation before any real expenditure.
