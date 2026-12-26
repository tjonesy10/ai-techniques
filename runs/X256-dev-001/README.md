# X256: typed explicit policy under missing and conflicting facts

[Preregistered protocol](../../docs/delegation-typed-policy-protocol.md), freeze `f7981f051f4ad74c4383062babd2f89c927b0c3b`. Source adapter reads only literal domain/formula declarations from pinned DelegationCheck source; no third-party code executed. All six test domains and four formulas are cloned across typed evidence states. The 96 complete configurations correspond to author cases, and the 288 partial/conflict cases are local synthetic extensions. These are 16 logical state patterns per formula repeated across six domains.

| Policy | Exact route /384 | False eligible | Premature approval request | Unnecessary hold | Truth evaluations |
|---|---:|---:|---:|---:|---:|
| Missing/conflict=false | 192 | 12 | 180 | 0 | 384 |
| Missing/conflict=true | 192 | 156 | 36 | 0 | 384 |
| Conflict latest=true, missing=false | 192 | 90 | 102 | 0 | 384 |
| Exact completion | 384 | 0 | 0 | 0 | 864 |

All reach 96/96 on complete rows; the extension distinguishes them. Exact completion identifies 78 eligible, 114 definitely approval-gated, 192 unresolved (96 missing, 96 reconcile); not every missing or conflicting observation is a reason to stop. A supposedly conservative false-fill grants 12 false eligibility outcomes, because an exception's negative predicate reverses the effect of filling with false. Completion uses 2.25x the number of Boolean evaluations, but avoids guessing; candidate CPU time for all four policies together 0.001213s, process peak RSS 13312 KiB. Excludes parse, serialization, audit and repeat; no actual model or human interaction cost.

Independent truth-mask evaluator checked all 1,536 receipts, all pivotal queries and six deliberately corrupted receipts, and repeat matched SHA256 `f58328829654a5790fe810fe247a785fa6f0e5c28eb45fce7054f3986746424e`. All six gates passed. No separate replication or broad policy language understanding; no real action, exact scoped approval, or physical power measurement. Next: bind typed policy results to exact operation and current approval scope without treating a plain information answer as authority.

Reproduce using the pinned source documented in protocol:
```sh
python -m tools.x256_typed_policy /tmp/delegation-explicit-rules.py /tmp/x256.json
python -m tools.x256_typed_policy_audit /tmp/x256.json
```
