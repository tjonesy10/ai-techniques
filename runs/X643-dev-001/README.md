# X643: explicit authority interleavings

[Protocol](../../docs/authority-interleaving.md) | [Actual Rust CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53172816828) | [Receipt](receipt.json)

All 24 frozen materialized cases passed. The three child processes acquired provider locks and independently observed revocation attempts fail with SQLITE_BUSY before the child was permitted to publish. Six historical publications persisted; revocation before publication held, and revocation after publication prevented replay. All 15 unavailable-store cases held, with no missing store accidentally created. Nine authority holds. The six cached-grant counterfactuals are labels derived from the case design, not a separately executed mutant. All 174 earlier Rust integration rows matched prior recorded rows exactly and all 1,152 Rust decision cases passed. New CI step took 1.96 wall seconds (not an adopted performance claim). No external effects, remote grant guarantee, or formal refinement proof.

Next: stop expanding synthetic authority-only cases indefinitely. Apply the verified workflow to a bounded real read-only research workload and distinguish source acquisition, candidate computation, verification and publication, including failure recovery. Remote authorization requires a separate contract.
