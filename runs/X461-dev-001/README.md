# X461: Evidence reuse and query-cost-aware family expansion

[Protocol](../../docs/wsp-evidence-reuse-protocol.md) · [Score](score.json) · [Independent audit](audit.json) · [Preregistration](preregistration.json).

Fresh 32 <=3-state, 48 four-state and eight 5/6-state substring detectors. Complete audited family of 57,068 distinct behaviors, 1,054 small. All 80 inside the bound exact for all arms; no wrong in-family candidate, no hold. All eight deliberately outside the bound nevertheless produce wrong singletons before independent probes. These are conditional identifications, not an unrestricted certificate.

| Arm | Exact inside bound | Queries | Symbols | Repeated queries | Selection CPU s | Wrong outside | Wrong after panel |
|---|---:|---:|---:|---:|---:|---:|---:|
| cold | 80/80 | 1280 | 5110 | 0 | 0.9092 | 8/8 | 1/8 |
| cost | 80/80 | 1330 | 3817 | 0 | 0.9321 | 8/8 | 0/8 |
| retained | 80/80 | 1253 | 4175 | 0 | 0.1367 | 8/8 | 0/8 |
| reset | 80/80 | 1828 | 6481 | 219 | 0.6217 | 8/8 | 1/8 |

Retained evidence saved 2,306 symbols (47.2%) over restarting on the four-state cohort (2,577 vs 4,883; 771 vs 1,346 calls). Within the bound vs cold it used 18.3% fewer symbols, 2.1% fewer calls and ~85% less selection CPU. The cost-aware direct policy used the fewest symbols (25.3% less than cold) but 50 more calls. Select the policy by joint query count, symbol cost and CPU; no remote latency or price measured. The panel of longer words adds 16 calls and 240 symbols per singleton, 1,408 calls/21,120 symbols per arm, so separately charge its considerable cost; retained and cost reject all eight outside controls, cold/reset miss one each. No finite panel establishes adequacy outside the declared family.

Primary CPU 3.9834 s including shared bank 0.7024 s, peak 72776 KiB; independent exhaustive labeled-bank/transcript audit 6.5677 CPU s. 352 histories replayed, two mutated receipts rejected, compressed receipt repeat byte identical; six gates pass. No LLM, compilation, remote oracle latency or energy measurement. All selection CPU excludes bank setup, independent audit and the panel; total primary CPU includes bank and panel. The panel is a diagnostic rather than an assertion of trust; future admission must require the externally warranted family bound.

Commands from repo root:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.x461_wsp_reuse /tmp/x461
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.audit_x461_wsp_reuse /tmp/x461
cmp /tmp/x461/receipts.json.gz runs/X461-dev-001/receipts.json.gz
```

Next: use a new typed observation interface with incomplete, conflicting and noisy language evidence and no oracle labels passed into the proposer. Preserve reset and authority separately. This extends bounded synthesis into the harder perception and revision problem rather than re-running exact family enumeration.
