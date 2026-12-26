# X112: guarded expansion under plausible erroneous observations

[Protocol](../../docs/guarded-hypothesis-expansion-experiment.md) · [Summary](summary.json) · [Audit](audit.json) · [Repeat](repeat.json)

**Stronger noise confirmed the conditional safety result, but the registered primary and lazy efficiency gates fail.** At plausible1 budget32 expanded cost-aware solved 192/192, no wrong, vs uniform 188/192; +2.08pp misses +5pp gate. It used 1,403 units vs 2,646. Lazy guard also solved 192/192, with 1,387 units, but only 0.9% fewer affordable partition evaluations (target 20%). Each evaluation was cheaper: 15.18M vs 31.31M actual bitset intersections (51.5% reduction, supplemental diagnostic, not the registered gate).

In plausible2 budget48, expanded two-error and lazy two-error both solved 192/192, zero wrong. The lazy guard used 1,660 vs 1,715 units, with 4.5% fewer partition evaluations (fails gate), but 56.5% fewer bitset intersections. Across all tasks/budgets, actual lazy decision CPU was 6.366s vs expanded1 13.951s and 14.347s vs expanded2 29.916s; grammar preparation shared/precomputed. This is useful evidence for staged search but not a pass of the frozen efficiency metric.

**Model and noise assumptions matter:** at plausible1 budget32 small1 released 8 wrong and small2 nine; at plausible2 budget48 uniform1 15 wrong, lazy1 two wrong, small2 three wrong. In matching-bound expanded or guarded arms, zero wrong across all budgets. Do not conflate the ability to verify against a supplied grammar with knowing the correct grammar or maximum error count.

## Frozen task and aggregate outcomes

192 new target codes, 112 distinct signatures; 20 target codes outside the smaller family. Small/expanded classes 148/420. Credible wrong answers supplied from alternative grammar predictions (initial for plausible1; initial and first paid for plausible2). These are deliberately corrupted synthetic observations, not actual human responses. All 192 initial errors occurred in each regime. Some two-error policies fall back to any alternative expanded label when no consistent alternate prediction exists; summary records fallback counts.

| Regime | Budget | Policy | Correct | Wrong | Abstain | Query units | Questions | Candidate partition evaluations | Bitset intersections |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| plausible1 | 8 | expanded1-uniform | 67 | 0 | 125 | 1499 | 415 | 0 | 0 |
| plausible1 | 8 | expanded1-cost | 171 | 0 | 21 | 1333 | 744 | 68400 | 22362548 |
| plausible1 | 8 | expanded2-cost | 3 | 0 | 189 | 1347 | 768 | 68928 | 33742944 |
| plausible1 | 8 | small1-cost | 169 | 9 | 14 | 1152 | 663 | 65734 | 9095750 |
| plausible1 | 8 | small2-cost | 18 | 5 | 169 | 1333 | 758 | 68708 | 14187687 |
| plausible1 | 8 | lazy1-guard | 175 | 0 | 17 | 1341 | 742 | 68322 | 9835606 |
| plausible1 | 8 | lazy2-guard | 6 | 0 | 186 | 1355 | 768 | 68928 | 14270967 |
| plausible1 | 16 | expanded1-uniform | 165 | 0 | 27 | 2337 | 526 | 0 | 0 |
| plausible1 | 16 | expanded1-cost | 192 | 0 | 0 | 1403 | 765 | 93695 | 31310550 |
| plausible1 | 16 | expanded2-cost | 146 | 0 | 46 | 2201 | 1150 | 130959 | 65721171 |
| plausible1 | 16 | small1-cost | 172 | 8 | 12 | 1165 | 666 | 81722 | 11441300 |
| plausible1 | 16 | small2-cost | 158 | 9 | 25 | 1950 | 1045 | 124316 | 26175312 |
| plausible1 | 16 | lazy1-guard | 192 | 0 | 0 | 1387 | 758 | 92853 | 15181124 |
| plausible1 | 16 | lazy2-guard | 147 | 0 | 45 | 2251 | 1173 | 134268 | 31161894 |
| plausible1 | 32 | expanded1-uniform | 188 | 0 | 4 | 2646 | 574 | 0 | 0 |
| plausible1 | 32 | expanded1-cost | 192 | 0 | 0 | 1403 | 765 | 93695 | 31310550 |
| plausible1 | 32 | expanded2-cost | 185 | 0 | 7 | 2699 | 1316 | 156711 | 78973776 |
| plausible1 | 32 | small1-cost | 172 | 8 | 12 | 1165 | 666 | 81722 | 11441300 |
| plausible1 | 32 | small2-cost | 171 | 9 | 12 | 2109 | 1099 | 132710 | 27974346 |
| plausible1 | 32 | lazy1-guard | 192 | 0 | 0 | 1387 | 758 | 92853 | 15181124 |
| plausible1 | 32 | lazy2-guard | 185 | 0 | 7 | 2713 | 1331 | 158761 | 41237370 |
| plausible1 | 48 | expanded1-uniform | 191 | 0 | 1 | 2676 | 579 | 0 | 0 |
| plausible1 | 48 | expanded1-cost | 192 | 0 | 0 | 1403 | 765 | 93695 | 31310550 |
| plausible1 | 48 | expanded2-cost | 185 | 0 | 7 | 2804 | 1351 | 162140 | 81810795 |
| plausible1 | 48 | small1-cost | 172 | 8 | 12 | 1165 | 666 | 81722 | 11441300 |
| plausible1 | 48 | small2-cost | 171 | 9 | 12 | 2124 | 1104 | 133835 | 28219410 |
| plausible1 | 48 | lazy1-guard | 192 | 0 | 0 | 1387 | 758 | 92853 | 15181124 |
| plausible1 | 48 | lazy2-guard | 185 | 0 | 7 | 2818 | 1366 | 163986 | 43619397 |
| plausible2 | 8 | expanded1-uniform | 0 | 13 | 179 | 1526 | 435 | 0 | 0 |
| plausible2 | 8 | expanded1-cost | 0 | 0 | 192 | 930 | 561 | 63354 | 20987676 |
| plausible2 | 8 | expanded2-cost | 48 | 0 | 144 | 1342 | 763 | 68818 | 33700512 |
| plausible2 | 8 | small1-cost | 0 | 0 | 192 | 930 | 561 | 63354 | 8825904 |
| plausible2 | 8 | small2-cost | 109 | 3 | 80 | 1372 | 755 | 68642 | 14176764 |
| plausible2 | 8 | lazy1-guard | 0 | 2 | 190 | 930 | 561 | 63354 | 8825904 |
| plausible2 | 8 | lazy2-guard | 92 | 0 | 100 | 1401 | 766 | 68884 | 14268372 |
| plausible2 | 16 | expanded1-uniform | 0 | 14 | 178 | 2578 | 565 | 0 | 0 |
| plausible2 | 16 | expanded1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 23017512 |
| plausible2 | 16 | expanded2-cost | 192 | 0 | 0 | 1715 | 920 | 112302 | 56367990 |
| plausible2 | 16 | small1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 16 | small2-cost | 172 | 3 | 17 | 1523 | 823 | 100664 | 21165849 |
| plausible2 | 16 | lazy1-guard | 0 | 2 | 190 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 16 | lazy2-guard | 192 | 0 | 0 | 1660 | 878 | 107170 | 24450300 |
| plausible2 | 32 | expanded1-uniform | 0 | 15 | 177 | 2650 | 566 | 0 | 0 |
| plausible2 | 32 | expanded1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 23017512 |
| plausible2 | 32 | expanded2-cost | 192 | 0 | 0 | 1715 | 920 | 112302 | 56367990 |
| plausible2 | 32 | small1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 32 | small2-cost | 172 | 3 | 17 | 1523 | 823 | 100664 | 21165849 |
| plausible2 | 32 | lazy1-guard | 0 | 2 | 190 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 32 | lazy2-guard | 192 | 0 | 0 | 1660 | 878 | 107266 | 24501906 |
| plausible2 | 48 | expanded1-uniform | 0 | 15 | 177 | 2650 | 566 | 0 | 0 |
| plausible2 | 48 | expanded1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 23017512 |
| plausible2 | 48 | expanded2-cost | 192 | 0 | 0 | 1715 | 920 | 112302 | 56367990 |
| plausible2 | 48 | small1-cost | 0 | 0 | 192 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 48 | small2-cost | 172 | 3 | 17 | 1523 | 823 | 100664 | 21165849 |
| plausible2 | 48 | lazy1-guard | 0 | 2 | 190 | 930 | 561 | 69018 | 9652494 |
| plausible2 | 48 | lazy2-guard | 192 | 0 | 0 | 1660 | 878 | 107266 | 24501906 |

## Cost and verification

Shared grammar prep 0.730s; entire candidate 84.003s shell, 83.929s internal, peak 55,040 KiB. Actual per-policy decision time over all 1,536 outcomes per arm: expanded1-uniform 0.0772s, expanded1-cost 13.9505s, expanded2-cost 29.9163s, small1-cost 5.6907s, small2-cost 11.6079s, lazy1-guard 6.3661s, lazy2-guard 14.3471s. The 1+sum(abs(input)) cost units are synthetic effort; not money, runtime or measured human effort. Report decision CPU separately; no physical energy.

Independent NumPy auditor recomputed 10,752 outcomes, 43,050 paid queries, 4,489,684 scored partitions, 1,235,996,156 bitset intersection counts, selected alternative labels and full signature identity. Nine deliberate corruptions rejected. Audit 8.431s. Full repeat 78.290s shell, identical receipt SHA-256. No use of external neural model.

## Reproduce

```bash
python tools/guarded_hypothesis_expansion.py /tmp/local-out
OPENBLAS_NUM_THREADS=1 python tools/guarded_hypothesis_expansion_audit.py /tmp/local-out
```

Next: test pruned partition indexes with independently measured actual decision-cost gate, and more realistic missing/conflicting evidence without a known error budget.
