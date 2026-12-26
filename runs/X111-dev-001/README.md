# X111: cost-aware active specification learning under noisy evidence

[Protocol](../../docs/active-specification-query-experiment.md) · [Summary](summary.json) · [Audit](audit.json) · [Repeat](repeat.json)

**Registered gate passes in the authored finite task.** For budget16 noisy targets, cost-aware robust queries solved all 192, no wrong release. Uniform solved 168 (87.5%) with 2,127 cost units; balance solved 192 with 1,217, cost-aware used 1,142 (5.95 units/correct). That is 46.3% fewer simulated units than uniform and 6.2% fewer than balance, but required 646 questions vs balance 365. Expensive question selection is justified only if saved query units matter. All expanded robust policies had zero wrong releases across all budgets/regimes.

**Caution:** the single synthetic corruption may be especially informative: shifting the first component by +1 can rule out many plausible models, using up the one mismatch allowance. Clean budget16 cost-aware solves 177/192 (92.2%), worse than balance 180/192. A model that tolerates a bounded known error is not guaranteed safe if the hypothesis family or error model is wrong. Narrow grammar released 56 wrong clean and 20 wrong noisy at budget16; fragile matching abstained on 22 noisy cases, with no wrong in this particular noise design. Test plausible in-family erroneous responses and adversarial changes next.

## All target code outcomes

192 target codes, only 90 distinct finite-domain signatures; expanded 148 classes, narrow 39. Results count code tasks not independent worlds. Costs are simulated units 1+sum(abs(input)); no human or monetary measurement. Initial example free.

| Regime | Budget | Policy | Correct | Wrong | Abstain | Query units | Questions | CPU scoring work (query evaluations) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| clean | 4 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| clean | 4 | uniform | 12 | 0 | 180 | 761 | 277 | 0 |
| clean | 4 | fixed-rich | 20 | 0 | 172 | 768 | 192 | 0 |
| clean | 4 | balance | 20 | 0 | 172 | 768 | 192 | 10752 |
| clean | 4 | cost-aware | 5 | 0 | 187 | 590 | 384 | 15108 |
| clean | 4 | fragile | 172 | 0 | 20 | 366 | 194 | 9800 |
| clean | 4 | narrow | 24 | 50 | 118 | 672 | 341 | 11646 |
| clean | 8 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| clean | 8 | uniform | 40 | 0 | 152 | 1488 | 432 | 0 |
| clean | 8 | fixed-rich | 48 | 0 | 144 | 1456 | 364 | 0 |
| clean | 8 | balance | 97 | 0 | 95 | 1300 | 446 | 33635 |
| clean | 8 | cost-aware | 88 | 0 | 104 | 1331 | 745 | 67217 |
| clean | 8 | fragile | 192 | 0 | 0 | 414 | 194 | 23874 |
| clean | 8 | narrow | 76 | 56 | 60 | 939 | 511 | 47703 |
| clean | 16 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| clean | 16 | uniform | 144 | 0 | 48 | 2511 | 590 | 0 |
| clean | 16 | fixed-rich | 48 | 0 | 144 | 2608 | 652 | 0 |
| clean | 16 | balance | 180 | 0 | 12 | 1675 | 640 | 75783 |
| clean | 16 | cost-aware | 177 | 0 | 15 | 1656 | 896 | 106643 |
| clean | 16 | fragile | 192 | 0 | 0 | 414 | 194 | 24034 |
| clean | 16 | narrow | 108 | 56 | 28 | 1003 | 543 | 66636 |
| clean | 32 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| clean | 32 | uniform | 189 | 0 | 3 | 2924 | 641 | 0 |
| clean | 32 | fixed-rich | 191 | 0 | 1 | 3195 | 945 | 0 |
| clean | 32 | balance | 190 | 0 | 2 | 1767 | 677 | 82482 |
| clean | 32 | cost-aware | 190 | 0 | 2 | 1850 | 962 | 116015 |
| clean | 32 | fragile | 192 | 0 | 0 | 414 | 194 | 24034 |
| clean | 32 | narrow | 108 | 56 | 28 | 1003 | 543 | 66636 |
| noisy | 4 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| noisy | 4 | uniform | 43 | 0 | 149 | 761 | 277 | 0 |
| noisy | 4 | fixed-rich | 20 | 0 | 172 | 768 | 192 | 0 |
| noisy | 4 | balance | 20 | 0 | 172 | 768 | 192 | 10752 |
| noisy | 4 | cost-aware | 18 | 0 | 174 | 590 | 384 | 15108 |
| noisy | 4 | fragile | 170 | 0 | 22 | 366 | 194 | 9800 |
| noisy | 4 | narrow | 108 | 20 | 64 | 672 | 341 | 11646 |
| noisy | 8 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| noisy | 8 | uniform | 120 | 0 | 72 | 1445 | 402 | 0 |
| noisy | 8 | fixed-rich | 48 | 0 | 144 | 1456 | 364 | 0 |
| noisy | 8 | balance | 191 | 0 | 1 | 1213 | 364 | 33268 |
| noisy | 8 | cost-aware | 192 | 0 | 0 | 1142 | 646 | 64548 |
| noisy | 8 | fragile | 170 | 0 | 22 | 414 | 194 | 23874 |
| noisy | 8 | narrow | 108 | 20 | 64 | 675 | 341 | 40943 |
| noisy | 16 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| noisy | 16 | uniform | 168 | 0 | 24 | 2127 | 485 | 0 |
| noisy | 16 | fixed-rich | 48 | 0 | 144 | 2608 | 652 | 0 |
| noisy | 16 | balance | 192 | 0 | 0 | 1217 | 365 | 45086 |
| noisy | 16 | cost-aware | 192 | 0 | 0 | 1142 | 646 | 79300 |
| noisy | 16 | fragile | 170 | 0 | 22 | 414 | 194 | 24034 |
| noisy | 16 | narrow | 108 | 20 | 64 | 675 | 341 | 42135 |
| noisy | 32 | passive | 0 | 0 | 192 | 0 | 0 | 0 |
| noisy | 32 | uniform | 192 | 0 | 0 | 2283 | 501 | 0 |
| noisy | 32 | fixed-rich | 191 | 0 | 1 | 3195 | 945 | 0 |
| noisy | 32 | balance | 192 | 0 | 0 | 1217 | 365 | 45086 |
| noisy | 32 | cost-aware | 192 | 0 | 0 | 1142 | 646 | 79300 |
| noisy | 32 | fragile | 170 | 0 | 22 | 414 | 194 | 24034 |
| noisy | 32 | narrow | 108 | 20 | 64 | 675 | 341 | 42135 |

## Resource and verification

Shared grammar preparation 0.075s; full candidate 11.733s shell (11.627s internal), peak 26,752 KiB. Across all budgets/regimes, policy decision time: passive 0.0056s, uniform 0.0188s, fixed-rich 0.0164s, balance 3.1560s, cost-aware 4.9833s, fragile 1.4281s, narrow 1.1997s. Selection time excludes simulator final scoring; full candidate includes it. Fixed/uniform policy loops do not evaluate future partitions. Measured CPU time is not the hypothetical oracle cost. Audit 2.056s; full same-code repeat 10.906s shell and every one of 10,752 outcome receipts byte-identical. No power measurements.

Independent NumPy audit reconstructed all target signatures and both candidate families, recomputed all 10,752 outcomes, 21,315 paid queries and 1,373,047 affordable partition evaluations; rejected seven deliberate corruption controls. No neural inference. Scope is 125 known inputs and stipulated finite grammar; an external user may be unable or unwilling to answer, wrong answers can be correlated, and model space can be incomplete. Do not infer correctness outside these conditions.

## Reproduce

```bash
python tools/active_specification_query.py /tmp/local-out
OPENBLAS_NUM_THREADS=1 python tools/active_specification_query_audit.py /tmp/local-out
```

No raw data required. Local full receipts reproducible from the frozen program.
