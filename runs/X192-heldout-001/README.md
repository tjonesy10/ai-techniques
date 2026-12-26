# X192: atomic clarification barely improves on ranked confirmation

[Protocol](../../docs/budgeted-source-clarification-protocol.md) · [registration](preregistration.json) · [source](source-manifest.json). Reused FinQA 1,147 questions (63 uniquely inferred eligible source formulas; 1,084 OTHER). Retrained unchanged X191 with unchanged data hashes and pinned requirements after the local environment reset. Python 3.12.16 plus threadpoolctl 3.8.0 now; ranking receipt and model digests differ from X191 (new replay, not byte-identical original). Independently recounted forced boosted 38/63 and actual 24/51, intent 32/63, fixed selective 5/5, matching original headline counts. The outcome comparison within X192 uses the same ranking receipts across arms. No new test fitting/thresholds.

**3/4 gates, primary superiority fails.** At the registered six-review-unit cap on X191's fixed intent gate, marginal and balanced each release 29/63 exact versus ranked 28/63 (+1.59pp, below +5pp). Total review units 134 vs 133; cost per exact release 4.62 vs 4.75, a 2.72% modeled reduction. All perfect reviewer releases exact by construction and independently checked. At cap3, simple ranked is better (24 vs 22); at cap8+ all reach the scoped ceiling 30. Loose scope buys 38 vs 36 at cap6 and more total releases, but spends substantially more review units on out-of-scope requests. No evidence of real reviewer accuracy or efficiency.

| Scope | Cap | Ranked exact / units | Marginal exact / units | Balanced exact / units |
|---|---:|---:|---:|---:|
| fixed | 3 | 24 / 115 | 22 / 115 | 22 / 115 |
| fixed | 5 | 27 / 128 | 28 / 130 | 28 / 130 |
| fixed | 6 | 28 / 133 | 29 / 134 | 29 / 134 |
| fixed | 8 | 30 / 139 | 30 / 140 | 30 / 140 |
| fixed | 12 | 30 / 147 | 30 / 148 | 30 / 148 |
| loose | 3 | 30 / 206 | 29 / 206 | 29 / 206 |
| loose | 5 | 35 / 229 | 36 / 230 | 36 / 230 |
| loose | 6 | 36 / 238 | 38 / 238 | 38 / 238 |
| loose | 8 | 40 / 251 | 39 / 250 | 39 / 250 |
| loose | 12 | 41 / 266 | 41 / 267 | 41 / 267 |

Candidate availability ceiling with correct proposed operator 59/63 overall, fixed scope 30, loose scope 42. At cap6 fixed consumes 19 review units on OTHER, loose 74. In noisy diagnostic flipping the first operand answer for hash-selected roughly one-eighth of requests, ranked 26/138, marginal/balanced 27/139 (exact releases / units), no erroneous release observed under that single pattern. A false positive and incorrect pair can be accepted in principle; the deterministic noise pattern does not establish robust human-verifier behavior. No-review actual X191 replay releases 24 correct and 27 wrong, unlike simulated reviewers; do not claim real automatic accuracy improvements.

**Audit:** 37,851 policy receipts, 5,984 simulated responses replayed by independent source adapter and independent rank/question/filter/charge verifier; six corrupted controls rejected; both clarification replays byte-identical. First audit halted immediately because X189 receipt schema has no X191 calibrated field; adapter now checks it separately. Second audit halted at duplicate Counter keyword; prefixed status keys. Both corrections frozen before retry; no changes to candidate decisions, review budgets, labels or gates. [Audit](audit.json) · [rank model timing](ranking-timing.json) · [first](timing.json) · [repeat](repeat-timing.json).

CPU model refit+dev/test score took 19.970s, 514,004 KiB peak; clarification 0.610s / 198,960 KiB, 0.703s repeat; independent audit 2.831s / 191,048 KiB. These are separate process wall times, not human minutes. Review units are modeled yes/no operations. Raw questions and receipts local; no power, external reviewer or real action.

Reproduce:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m tools.x191_run /path/to/finqa /tmp/x192-ranking
python -m tools.x192_run /path/to/finqa /tmp/x192-ranking /tmp/x192-first
python -m tools.x192_run /path/to/finqa /tmp/x192-ranking /tmp/x192-repeat
python -m tools.x192_audit /path/to/finqa /tmp/x192-ranking /tmp/x192-first /tmp/x192-repeat /tmp/x192-audit.json
```

Next: evidence from a fresh domain with explicit hierarchical headers and real answer strings, rather than another FinQA replay. Human clarification is not a substitute for measuring semantic binding.
