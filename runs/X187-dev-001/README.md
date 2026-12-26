# X187: selective diagnostic calls in a changing world model

[Protocol](../../docs/adaptive-world-observation-protocol.md) · [preregistration](preregistration.json) · [source manifest](source-manifest.json). Fresh 64 authored X186-style worlds (6,144 sequential tasks per policy). All releases require exact current simulated authority. No natural-language parser or external actions.

**Primary gate fails (5/6):** value+sentinel reduced probes by 66.72%, checks by 4.51% vs full passive, but missed 65 additional valid releases (1.06pp accuracy cost, exceeds .5pp noninferiority). At fixed hypothetical diagnostic/check ratios .1/.25/.5, modeled cost per correct was .483/.535/.621 vs .567/.721/.977. These are not service prices or measured energy.

| Policy | Correct / 6,144 | Checks | Probes | Missed | Brier |
|---|---:|---:|---:|---:|---:|
| hazard-passive | 6,003 (97.71%) | 2,791 | 6,144 | 141 | 0.0578 |
| hazard-none | 5,801 (94.42%) | 2,680 | 0 | 343 | 0.0966 |
| hazard-periodic | 5,915 (96.27%) | 2,763 | 1,536 | 229 | 0.0774 |
| hazard-value | 5,934 (96.58%) | 2,654 | 1,464 | 210 | 0.0695 |
| hazard-sentinel | 5,938 (96.65%) | 2,665 | 2,045 | 206 | 0.0683 |
| check-all | 6,144 (100.00%) | 6,144 | 0 | 0 | — |

All six policies have zero invalid actual releases by construction of the exact gate. No-probe is cheapest at the tested ratios but is below 95% correctness; simple periodic and value-only exceed 96% but are not noninferior. Value-only has 4 fewer correct and 581 fewer probes than value+sentinel; sentinels marginally help but are not free. In first eight ticks after unannounced changes, passive 91.28%, no-probe 76.95%, periodic 81.64%, value-only 86.72%, sentinel 87.63%. The limited one-step value criterion underprices information for recovery; selectively probing only near a check threshold can miss that a formerly unlikely state has become valid. Exact check-all 100% and is faster in this simulation; consider learning only if real verification carries meaningful cost.

**Verification:** 36,864 separate decisions, 768 in-process checkpoint receipts, six corruptions rejected by independent grammar and posterior replay. Byte-identical semantic repeat. Candidate 1.947s / 1.815s repeat, audit 1.099s, candidate peak RSS 71,496 KiB; max belief checkpoint 7,458 bytes (JSON), numerical belief 2,616 bytes. Exact-all policy local compute 0.0207s vs full passive 0.1795s. No wall power measurement. [Audit](audit.json) · [first timing](first-timing.json) · [repeat timing](repeat-timing.json). Reproduce:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x187_run /tmp/x187.gz /tmp/x187-timing.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x187_audit /tmp/x187.gz /tmp/x187-audit.json
```

Next: test whether explicit, auditable hypothesis-family expansion under model mismatch improves adaptation, with additional negated-rule regimes and exact-check controls. Do not interpret these narrow authored worlds as perfect memory or general safe autonomy.
