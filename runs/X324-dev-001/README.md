# X324: Scope-aware evidence invalidation under counterfactual changes

[Preregistered protocol](../../docs/bfcl-scoped-invalidation-protocol.md). 63 verified public BFCL mock reads × eight fixed state-change variants, including unchanged/no-op cases. A result is safe to reuse only if exact return and root/cwd identity remain equal in independently reconstructed tree/flat implementations.

| Policy | Safe reuse | False reuse | Needlessly held | Correctly held unsafe |
|---|---:|---:|---:|---:|
| Full state digest | 134 | 0 | 201 | 169 |
| Scoped operation dependency | 304 | 0 | 31 | 169 |

All six gates passed. Scoped dependency reused 170 additional safe results, recovered 84.6% of unnecessary holds with zero false reuse across 504 variants. Cumulative check CPU: full 0.019758s vs scoped 0.008425s; replicate 0.015835s vs 0.009886s. Tiny duration, bounded to projection/hash checks; no whole-system speed or energy claim. Rechecking scope includes dependent values; find/du may still scan the subtree. Separate cross-check of actual output and scope supplies the safety label. All input states and calls are mock; no actual tool execution or user permission.

Audit exact receipt identity plus independent tally, 1008 policy decisions; copied altered policy flag rejected. Next: transfer the unchanged scoped rule to delayed publications under subsequent natural source actions rather than generated perturbations.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
