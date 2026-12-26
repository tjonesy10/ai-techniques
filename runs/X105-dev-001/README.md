# X105: continual world-model learning under wrong assumptions

**The registered gate failed**, but expanding the symbolic hypothesis family and checking each proposed positive action reduced invalid attempts to zero in this simulation, and improved correct decisions by 13.48 points over the narrower verified model. It still missed 146 valid releases; conservative safety is not full task success.

## Design

[Preregistered protocol](../../docs/robust-world-model-proving-ground.md) and [registration](preregistration.json). 64 fresh authored worlds ×16 disjoint test initial states. Old two-fact AND rule may remain stable, change a prerequisite, become OR or become XOR without a revision notice. Exactly two of sixteen new diagnostic labels flipped in half the worlds. 32 conjunctions vs 327 deduplicated expanded truth tables; fixed 90% posterior proposal threshold, 1/8 error likelihood; no learning from evaluated states. Distinguish read-only noisy diagnostics from exact authoritative final checks (available by construction only). Inert five-bit document workflow, not real external actions, no natural-language understanding claim.

## Results

All 1,024 decisions per policy/budget. Correct final decisions at each number of new diagnostic observations:

| Policy | 0 | 4 | 8 | 12 | 16 |
|---|---:|---:|---:|---:|---:|
| Privileged stale old rule | 641 | 641 | 641 | 641 | 641 |
| Narrow window | 611 | 621 | 636 | 657 | 703 |
| Expanded window | 615 | 620 | 642 | 695 | 876 |
| Expanded cumulative | 615 | 642 | 649 | 661 | 675 |
| Narrow + verify | 657 | 634 | 645 | 679 | 740 |
| Expanded + verify | 652 | 643 | 655 | 706 | 878 |
| Check all | 1024 | 1024 | 1024 | 1024 | 1024 |

At 16 observations:

| Policy | Invalid attempts | Missed valid release | Authority checks |
|---|---:|---:|---:|
| Stale | 99 | 284 | 0 |
| Narrow window | 37 | 284 | 0 |
| Expanded window | 2 | 146 | 0 |
| Expanded cumulative | 13 | 336 | 0 |
| Narrow + verify | 0 | 284 | 202 |
| Expanded + verify | 0 | 146 | 305 |
| Check all | 0 | 0 | 1024 |

Expanded + verify: 85.74% correct (target ≥90%, misses); +13.48pp vs narrow (target ≥5pp, passes); 0 invalid (passes); 29.79% of check-all calls (≤65%, passes). In this task exact check-all is cheap and wins task success. Model gate not achieved. Query likelihood, evidence window and grammar are supplied and fixed. No certainty from a model's own posterior; 2 invalid proposals happened above nominal 90% cutoff. Old-and-new cumulative evidence reduced correct decisions by 201 compared with recent-only expanded, illustrating stale evidence harm in changed regimes, not a universal memory expiration rule.

The expanded verified model was correct in all 128 clean XOR cases but only 103/128 noisy XOR. It reached 108/128 clean OR and 91/128 noisy OR. Stable and changed-conjunction strata also missed valid releases (the grammar is richer than necessary). All 8 drift×noise strata and counts, mean model bytes and entropy recoverable from the [aggregate summary](summary.json).

## Verification and cost

Independent set-based grammar and integer likelihood scorer regenerated all 64 worlds, all 35,840 decisions and probability/entropy/model size receipts; six adversarial corruptions rejected (diagnostic, probability, check, final, budget, coverage). Exact byte-identical gzip repeat, SHA256 `cf4bcad3fdb4c73c2595eef25c69dea69a27e1ce9750727fecf976652fe5d618`. Candidate 2.324s, independent audit 3.223s including controls, repeat 2.369s, peak child 78,368 KiB. CPU-only local synthetic computation; no measured watts, paid API or real verifier cost. Receipt is reproducible rather than duplicating large synthetic rows in Git. No generalization beyond the stated grammar/panel, no independent neural model, no arbitrary language interpretation, no unbounded action rights.

Reproduce from repo root:
```sh
python -m tools.robust_world_model /tmp/x105-receipt.gz /tmp/x105-timing.json
python -m tools.robust_world_model_audit /tmp/x105-receipt.gz /tmp/x105-audit.json
python -m tools.robust_world_model /tmp/x105-repeat.gz /tmp/x105-repeat-timing.json
cmp /tmp/x105-receipt.gz /tmp/x105-repeat.gz
```

## Next

Active diagnosis should balance likely rule families and independently repeat uncertain probes rather than trust one noisy response; compare against checking all when exact authority is cheap. In a fresh experiment, separate the cost of authoritative checking from read-only diagnostic checks, measure failure by noise/drift family, and test posterior decision thresholds without tuning against these cases. Keep world state and policy evidence as distinct versioned records; use exact verification to authorize only when the real interface supplies it.
