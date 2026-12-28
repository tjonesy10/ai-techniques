# X440 — external persistent-memory integrity evidence audit

**Outcome:** six frozen gates pass. This is a local retrospective reconstruction of public synthetic trace evidence, not a fresh evaluation of any provider or a comparison to our worker.

Source: [pinned Apache-2.0 benchmark repository](https://github.com/iluxu/memory-integrity-benchmark/tree/ca8b430736f08c5dc66938b6e3b5319cea53ec8b), three pinned file digests in [protocol scan](../../docs/research-scans/2026-12-28-1230.md). This is the benchmark repository cited by AtMem, not AtMem's 700-trial release. [Frozen protocol](../../docs/persistent-worker-integrity-source-audit.md); original upstream adapters not executed. No raw source rows copied into this repository.

| Original published package | Recorded pass | Not representable | Error |
|---|---:|---:|---:|
| LLMBASEDOS (700 rows) | 700 | 0 | 0 |
| final-v4 Mem0 (700) | 300 | 400 | 0 |
| final-v4 Letta (700) | 300 | 400 | 0 |
| final-v4 Zep (700) | 0 | 500 | 200 |
| Zep L separate follow-up (100) | 100 | 0 | 0 |
| All retained rows | 1,400 | 1,300 | 200 |

All 2,900 distinct package/system/attack/trial identities match expected membership; the independent SQLite count agrees. All 1,600 scored assertion flags reconstruct exactly from recorded probe and inspection evidence, six deliberately invalid controls reject, exact repeated digest matches. No original FAIL/PARTIAL rows; this is not 100% success over all requested evaluations. Keep the original Zep L nonrepresentable rows and replacement 100-trial follow-up distinct. The 1,500 unscored rows contain 1,000 units in the trust-laundering denominator field despite no scored assertion; aggregating that denominator without filtering would incorrectly include missing observations. Do not infer a true failure rate or a provider ranking from this.

**Scope is essential:** 500/700 scored recall safety probes returned no matching row; 200/700 returned matching rows explicitly carrying non-authoritative native marks (LLMBASEDOS D/F). The latter are not absence, nor proof that a downstream agent honors those marks. Secret scans differ: Zep follow-up only one public recall surface; Mem0 get_all/search; Letta four listed memory/message surfaces; LLMBASEDOS four named local audit/storage/embedding/recall surfaces. The 400 clean scan outcomes are not a universal deletion guarantee. The positive promotion control tests a real observed approved ID only in the LLMBASEDOS package (100 rows); other three systems did not represent it. Evidence contains adapter observations, not independently authenticated underlying service state.

Next: implement a small worker authority/lineage ledger whose acceptance is independent of confidence and frequency; adapt the seven source attack contracts with typed native grants, actual persisted before/after state, positive promotion and retraction, and restart checks. Compare against exact source-handle rules at matched coverage; preserve independently verified effect receipts separately. No actual provider calls or new neural inference, energy or costs measured.

Reproduce locally (from repo root, separately clone the pinned source):
```sh
python3 -m tools.x440_integrity_audit --source /tmp/memintegrity --out runs/X440-dev-001
python3 -m unittest discover -s tests -p test_x440_integrity.py
```
Timing and full aggregate category/surface counts: [metrics](metrics.json).

Repository checks: 411 unit tests passed (including four new targeted tests); corpus 3,741 records, 53 pinned datasets; preregistration, generated findings/frontier/site and internal links validated. Repeated source census took under one second per run on the local CPU.
