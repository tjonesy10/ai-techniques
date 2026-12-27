# X397: Exact accounting and ordered receipts

[Protocol](../../docs/orchestration-accounting-mutations.md), inspired by the cost-overwrite mutant in the [formal orchestration review](../../docs/formal-verification-agent-systems.md). Freeze abe32427450c88bb7078a0d471a4a58088e43a87. Initial independent audit aborted on a counter container error; [preserved error](initial-audit-error.txt). Corrected audit accumulator only in 17d153c887383b0f42c4cdad2e9c028ac11df2ec, then audited the unchanged original scored fixtures. No model inference, actual payment, or energy measurement.

| Check | Valid accepted (512) | Invalid accepted (3,072) | Invalid rejected | Predicate CPU (s) |
|---|---:|---:|---:|---:|
| Cap | 512 | 2,304 | 768 | .00875 |
| Monotonic | 512 | 1,792 | 1,280 | .00866 |
| Exact charged total | 512 | 1,280 | 1,792 | .00734 |
| Ordered receipt conformance | 512 | 0 | 3,072 | .01296 |

All 11 preregistered gates passed after audit correction; the initial audit did not pass. Each seed had 128 intact and 128 no-op valid traces and 1,536 invalid traces. No equivalent invalid-label mutants. Exact cost rejects every numerical mutant; five receipt-only families each retain 256 false acceptances under exact cost. All are rejected by checking exactly which charge occurs and how the receipt list evolves. Monotonicity misses persistent overcharge and double retry. All arms also check trace length, so truncation is rejected even by the cap baseline.

All 3,584 trace decisions agree with independent first-occurrence prefix replay. Audit rejects three modified decision/trace receipts. Receipt validation cost 1.48x the cap in this run: 12.96ms for all traces, not end-to-end (shared fixture generation .555 CPU seconds, scoring process .687 CPU seconds before serialization, audit .582 CPU seconds before output write, combined scoring RSS 36,480 KiB). Early stopping means exact cost can be faster than cap despite more work on intact traces. These are short synthetic traces; timing includes per-predicate timer overhead; no long-ledger scaling or independent measurement of the cost of real authentication/persistence.

This is evidence that the stronger executable invariant separates the constructed corruptions; not a theorem about the Python implementation, a stochastic-agent gain, or proof of real cumulative spending. The oracle and candidate share the specified semantics but use distinct replay algorithms. Mutation families are deliberately targeted; counts are not an estimate of field failure rates.

Reproduce from repository root:

```sh
timeout 60 python tools/x397_accounting.py /tmp/x397.json
timeout 60 python tools/x397_accounting_audit.py /tmp/x397.json /tmp/x397-audit.json
```

Next: prove the local incremental receipt transition in Lean, then model independent concurrent retries, conflicting same-ID amounts, stale scope and pre-spend reservations. Test replay conformance against actual durable journal operations and measure cost as history grows. Do not treat proof or trace validation as external authorization.
