# X456: reversible, version-bound weight patches

All six frozen gates pass. This is a synthetic bounded recurrent attention/MLP specialist, not a pretrained model or an AI generating its own updates.

- 48 two-cell transactions and 48 reversals across 16 fresh programs and three precisions. All 3,276 one-step transitions (including EOS) and 864 sequence runs match full numerical reference traces.
- Exactly four scalar entries differ per two-edit patch (8–32 bytes), out of 5,088–56,328 dense bytes. All other tensors are unchanged. The immutable snapshot has a new revision even after restoration to its original weight digest.
- All 624 malformed/stale or extraneous candidate controls rejected; independent receipt audit reconstructs 4,140 trace digests and detects three corrupted receipts. Repeat receipt bytes identical. The receipt audit does not independently replay all negative control executions.
- Raw sparse candidate generation: 0.000400 CPU s for 48 changes, full compile 0.002339, direct source update 0.001422. **Checked** sparse transaction including canonical base/target compilation, digest, and immutable copy costs 0.016502 CPU s, 7.06x bare compilation, 11.60x direct source update. Small changed payload does not imply lower checked runtime or storage traffic. All three snapshots are dense; candidate construction copies second tensor. No power measured.
- Entire run 0.922 CPU s / 0.925 wall s; peak RSS 26796 KiB. No teacher calls or training.

Reproduce from frozen commit in `freeze`:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 -m tools.x456_wsp_patch /tmp/x456
python3 -m tools.audit_x456_wsp_patch /tmp/x456/receipts.json
python3 -m unittest tests.test_wsp_patch
```

[Protocol](../../docs/wsp-restricted-patch-protocol.md). The current snapshot is caller-supplied and trusted; the transformation is pure and has neither durable atomic publication nor authentication. A stale check cannot substitute for a compare-and-swap when publishers race. Next: model-proposed declarative edits from unseen task specifications, independent acceptance, ordinary code comparator. Do not optimize raw write speed before demonstrating a useful neural integration advantage.
