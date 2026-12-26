# X164: persistent text query board

**All preregistered gates passed.** Replayed 144 frozen controlled-language queries across six simulated evidence snapshots based on 297 actual frontier records. Cost revisions, new duplicate aliases, missing-reference arrivals, withdrawals, boundary changes, restoration and an irrelevant addition exercise reference-set invalidation. None of the synthetic observations changes the actual research ledger.

| Policy | Exact outcomes | Stale receipts | Wrong numeric releases | Query executions |
|---|---:|---:|---:|---:|
| Recompute | 864/864 | 0 | 0 | 864 |
| Selected-point cache | 801/864 | 70 | 27 | 199 |
| Full dependency cache | 864/864 | 0 | 0 | 254 |

The selected-point cache checks digests of previously resolved source IDs or reported candidates, but cannot see newly matching rows. It incorrectly answers when an alias becomes ambiguous and misses previously unknown references that become available. The dependency cache binds the question to all currently matching rows, including empty sets, and does not guess missing information. It reuses 610/864 cached responses (70.6% fewer grammar executions). Of 720 delayed receipts, 610 still match current source dependencies and are releasable; 110 must be held. The irrelevant final addition leaves all dependencies unchanged.

Measured first-run policy time including the shared index construction: recompute 91.27 ms, selected-point cache 75.56 ms, full dependency cache 78.98 ms (13.5% lower than recompute); repeat 96.39/75.79/77.24 ms (19.9% lower than recompute). These are local wall-clock estimates, not isolated hardware benchmarks. SQLite database sizes 212,992 and 237,568 bytes respectively. Process peak RSS 21,424 KiB first, 21,548 KiB repeat. Shared index time is charged in full to each policy; no power measurement.

Independent replay reconstructs all reference sets and revisions from the source and mutation plan and audits 3,312 receipts with Decimal arithmetic and source validation. Six tampered receipts rejected, byte-identical repeat. SQLite closes/reopens between every snapshot; no live concurrent writer or external publication was tested. The source content fingerprint is adequate for reversible read-only queries, not an authorization or idempotency mechanism for side effects.

## Reproduce

```sh
python tools/x164_run.py --make-plan
python tools/x164_run.py
python tools/x164_run.py --repeat
python tools/x164_audit.py
python -m unittest discover -s tests -q
```

See [registered protocol](../../docs/persistent-text-query-board-protocol.md), [mutations](mutations.json), [audit](audit.json), [source manifest](source-manifest.json). Reusable [board implementation](../../tools/text_query_board.py) composes the restricted query adapter and source-aware cache. Next: fresh natural-language semantic interpretation under the same typed query and verification boundary; enforce atomic source snapshots for any real publication.
