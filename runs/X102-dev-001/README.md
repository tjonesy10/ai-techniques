# X102: active diagnostic world-model repair

**Registered gate passes.** An inert, authored document-world simulator with supplied Boolean features, exact text grammar, hidden clearance, announced revision, and known conjunction hypothesis class. Compare read-only hypothetical checks, not exploratory real-world releases. [Protocol](../../docs/active-world-model-repair-proving-ground.md) · [preregistration](preregistration.json) · [summary](summary.json) · [receipt](receipt.json.gz.b64).

## Diagnostic budget versus actionable correctness

1,024 held-out initial situations per arm and budget (830 feasible). Each cell is correct / 1,024, with invalid *attempts* in parentheses. No external effects. Oracle current mask privileged; no diagnostics.

| Method | 0 checks | 1 check | 2 checks | 4 checks | 8 checks |
|---|---:|---:|---:|---:|---:|
| uniform | 699 (0) | 748 (0) | 810 (0) | 871 (0) | 950 (0) |
| balance | 699 (0) | 899 (0) | 937 (0) | 992 (0) | 1008 (0) |
| soft | 699 (0) | 888 (0) | 967 (0) | 1008 (0) | 1008 (0) |
| hard | 758 (183) | 836 (143) | 903 (92) | 965 (45) | 1017 (0) |
| oracle | 1024 (0) | 1024 (0) | 1024 (0) | 1024 (0) | 1024 (0) |

Four unweighted balanced queries give 992/1,024 (96.88%) correct versus uniform 871/1,024 (85.06%), +11.82pp, zero invalid attempts. Eight balanced queries give 1,008/1,024 (98.44%), zero invalid; both registered gates pass. Half the diagnostic budget (4 vs 8) beats uniform at eight (950/1,024). Soft-prior weighting attains 1,008 after four, the same as both balanced and soft at eight, and identifies exact rules in 38/64 worlds versus 10/64 unweighted at four. Soft weighting uses old policy only to prioritize information, retains all new-compatible rules and has zero false-safe predictions at every budget.

Hard nearest-edit control discards plausible rules and attempts 183 invalid releases at budget zero, 143 after one, 92 after two, 45 after four; zero in this census at eight, but the true rule remains discarded in one of 64 worlds. Its higher eight-check accuracy (1,017) is not a reason to permit unsafe hypothesis pruning. The full uncertainty space correctly abstains in 16 feasible cases at eight; all occur under added prerequisites (240/256 correct), while drop/swap/unchanged each 256/256. No new panel after scoring; insufficiently discriminating diagnostic states constrain recovery.

## Resource comparison at four checks

| Method | Diagnostics | Valid releases | Invalid attempts | Simulated plan actions | Target evaluations | Mean model bytes | Exact rule worlds |
|---|---:|---:|---:|---:|---:|---:|---:|
| uniform | 256 | 677 | 0 | 2210 | 18024 | 32.6 | 8 |
| balance | 256 | 798 | 0 | 2113 | 13472 | 16.0 | 10 |
| soft | 256 | 814 | 0 | 1995 | 12558 | 15.2 | 38 |
| hard | 256 | 771 | 45 | 1968 | 12373 | 14.3 | 36 |
| oracle | 0 | 830 | 0 | 1896 | 11605 | 13.5 | 64 |

Four balanced checks reduce simulated plan actions from 2,210 to 2,113 vs uniform while improving correctness; soft reduces to 1,995. Diagnostics are counted separately: they are not equal in cost to real actions in a live workplace. Shared effect-learning and old evidence: 768 old release/inspection demonstrations and 512 setter transitions. Across all arms, 2,048 diagnostic observations audited; the repeated hard-control trace intentionally reuses the same selection as balance, so count as an arm observation, not a unique external query. All per-mode and per-budget metrics in summary. No human review cost or real-world dollar estimate.

Candidate 1.317s wall, 1.277s CPU; audit 2.872s, repeat 1.117s; cumulative child RSS 63036 KiB. Fit/query/plan times over all budgets per arm: uniform 0.3028s, balance 0.2477s, soft 0.2504s, hard 0.1573s, oracle 0.1223s. No operating-power measurement or paid calls. Model record bytes exclude interpreter and simulator.

## Independent verification and reproducibility

Audit checked 25,600 decisions, 51,200 predictions, 2,048 diagnostic choices and outcomes, all intermediate observations and six deliberate corruptions. Independent set-based scorer replays every arm with prior X101 audit helper; exact repeat is not independent external replication. Receipt SHA256 `384710aba3dcbb27a4cfe317aab19fb1e75f1421aaf3711e32d923b5a8d45082`. 

```bash
python -m tools.active_world_model_repair --out /tmp/x102receipt.gz --timing /tmp/x102timing.json
python -m tools.active_world_model_repair_audit /tmp/x102receipt.gz --out /tmp/x102audit.json
base64 -d runs/X102-dev-001/receipt.json.gz.b64 > /tmp/x102reference.gz
cmp /tmp/x102receipt.gz /tmp/x102reference.gz
python -m unittest tests.test_active_world_model_repair -q
```

## Interpretation and next experiment

This supports active uncertainty reduction, not ML understanding of arbitrary business rules. The true rule was always in the initial hypothesis class; the simulator was a perfect read-only oracle, revision announced, setter effects stationary, diagnostic panel finite. Real observations may be noisy, incomplete, contradictory, or wrong. Next test use misspecified dynamics (disjunctions, negative preconditions, interaction), unreliable diagnostic responses and unannounced changes; track evidence provenance, inconsistency detection, recovery and the cost of abstaining. In real work obtain authorized diagnostic evidence; never use speculative external effects as experiments.
