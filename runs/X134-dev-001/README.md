# X134: optimality-aware plan revalidation

**Result:** all five preregistered gates pass. A previously verified minimum-change plan remains optimal under a shrinking option set if it remains feasible. Reusing any feasible plan after options expand is not safe if the stated goal is an optimal plan.

[Protocol](../../docs/dependency-plan-revalidation-protocol.md) · [preregistration](preregistration.json) · [summary](summary.json) · [source snapshot](../X133-heldout-001/source-manifest.json)

## Workload

All 216 X133 synthetic software inventory/goal cases, with actual release metadata from 29 API/wheel pairs. Eight synthetic policy/goal stages produce 1,728 scoped states. Stages restrict and restore options, then change the desired Requests version and repeat the goal. These are hypothetical constraints, not real recalls/yanks, vulnerabilities, or subsequent package releases. The source catalog and before-lock are unchanged, and all plans are advisory. Missing/corrupted source explicitly holds evaluation.

The candidate binds the current source-manifest hash, Python version, old lock, requested roots, allowed versions and objective to a scope digest. Proof reuse requires **trusted prior optimum**, unchanged objective identity, new domains that are subsets of old, and a still feasible plan (or prior proven infeasibility). The independent checker separately parses wheel metadata and enumerates all permitted portfolios; common packaging specifier semantics remain a shared dependency.

```bash
python -m tools.x134_run /tmp/x133-assets /tmp/x133-out/receipt.json /tmp/x134-out
python -m tools.x134_audit /tmp/x133-assets /tmp/x134-out/receipt.json /tmp/x134-out/audit.json
python -m tools.x134_run /tmp/x133-assets /tmp/x133-out/receipt.json /tmp/x134-repeat
cmp /tmp/x134-out/receipt.json /tmp/x134-repeat/receipt.json
```

Run X133 first using its pinned source snapshot. Candidate receipts and audit outcomes are not released to package managers.

## Comparison

| Policy | Exact optimum or infeasible | Suboptimal (still feasible) | Actual solves | Search nodes | Total changes |
|---|---:|---:|---:|---:|---:|
| Fresh | 1,728 | 0 | 1,728 | 41,802 | 4,452 |
| Feasibility-only reuse | 1,572 | 156 | 798 | 18,462 | 4,644 |
| Monotone proof reuse | 1,728 | 0 | 1,086 | 26,970 | 4,452 |

All arms correctly held 72 infeasible states (stage five), with no invalid compatible plan. Feasibility-only reuse caused 72 suboptimal outcomes on restoring httpcore and another 84 restoring all versions. Across stages with feasible plans it incurred 192 unnecessary changes; this includes tie-break differences and is a count of changed versions, not operational cost.

Proof reuse saved 37.15% solver invocations and 35.48% search nodes against fresh solve. Wall times (including repeated scoped checks) fresh 2.707 s, proof 2.586 s, feasible 2.507 s; repeat 3.314/2.583/2.521 s. First-run proof savings only 4.48% wall time: repeated constraint compilation/checking dominates this small workload. Candidate all-arm elapsed 8.007 s (repeat 8.587 s), peak RSS 62,132 KiB. Independent 135 distinct enumerations, 126,360 assignments, 1.840 s, peak RSS 75,160 KiB. No network/time cost, actual installation, or power measurement here.

Seven controls pass: wrong source identity, wrong goal, changed before inventory, forged scope hash, excluded version, missing/corrupt source. These controls evaluate trusted local artifact binding, not authentication or adversarial certificate proof. Independent replay matched all 5,184 outcomes and exact non-time candidate receipts across repeats. A previously infeasible scope followed by an even stricter scope is supported by the monotonicity rule but not present in this actual sequence; the 72 measured infeasible results occur under stage five.

## Consequence

A continually learning worker should distinguish truth of a current plan, optimality under a goal, and authorization to act. Reuse is safe only with a certificate and a known relation between old and new state. Finding that a plan still "works" is insufficient to avoid reconsideration when alternatives expand. Next make scopes explicit on the durable approval board and use independently verified plan drafts as a real task adapter. Optimize repeated typed compilation before more complex reuse policies.
