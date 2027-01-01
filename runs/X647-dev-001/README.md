# X647: bounded graph routing versus direct execution

[Protocol](../../docs/bounded-claim-graph.md) | [Passing actual Rust CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53182229757) | [Checks CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53182229854) | [Receipt](receipt.json)

Both arms matched all 60 frozen X646 materialized outcomes and the exact six-stage trace in each of two runs (240/240). The graph held seven malformed edge tables without invoking callbacks and held an unexpected runtime action before subsequent callbacks. Direct execution also held that action. The mutation tests use spy callbacks, not physical effects. Database authority, receipts, and source fencing remain the same independently checked local fixture. All 288 X639–X646 prior rows match, and all 1,152 Rust policy rows pass.

| Arm | CPU s, repeats | Wall s, repeats | Median CPU s | Routing function source bytes |
|---|---:|---:|---:|---:|
| Direct | 3.3554 / 3.5818 | 4.4346 / 6.4597 | 3.4686 | 192 |
| Graph | 3.1105 / 3.4435 | 4.1429 / 4.4774 | 3.2770 | 396 + 657 validation |

Median CPU difference 5.52% below the preregistered 10% adoption threshold. Graph validation takes about 2.27 microseconds per table in a separate 10,000-iteration loop. Two repetitions on shared CI hardware do not establish a stable speed advantage. The direct sequence is shorter and exposes the ordering contract; prefer it for this fixed six-stage workload. No upstream PocketFlow execution, new inference, or generalized graph comparison.

Initial CI [attempt](https://github.com/tjonesy10/ai-techniques/actions/runs/53182103659) failed before X647 measurements because the extracted settlement closure did not expose the publisher-first ambiguity case to the materialized-state assertion. [Failure excerpt](ci-initial-failure.log) preserved; one scope-only fix, no protocol or acceptance change.

Next: bind the exact historical model inference receipts behind the frontier ledger to checked claims. A valid ledger digest does not itself establish that the aggregate matches the original observation.
