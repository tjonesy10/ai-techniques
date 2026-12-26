# X217: case-scoped transactional checkpoints and closed-state tombstones

**4/4 preregistered gates**, but SQLite physical storage/log overhead erases much of the nominal efficiency advantage. On the exact paired X216 56-day sources (not a new holdout), bulk JSON, full-state delta and compact tombstone delta all produced precisely the same 10,433 receipts as the independently checked X216 reference (10,321 inbound events and 112 cutoffs; 8,705 action intents, 99 follow-ups, 13,487 report rows, 455 resolved cases). All 112 daily transactions write changed rows and metadata atomically, revalidate row digests and the expected root/prefix and reconstruct objects. Compact repeated exactly; 6 deliberately corrupted metadata/case/row inputs rejected. Final SQL census of all 774 cases, 455 tombstones, integrity check, root/count independent. No actual mail or new process-crash experiment.

| Policy | Logical checkpoint write + read | Observed transaction WAL bytes | Worker wall | Peak RSS |
|---|---:|---:|---:|---:|
| Bulk snapshot | 20,945,138 B | n/a | 2.612s | 56,340 KiB |
| Full-state SQLite delta | 18,071,346 B | 12,042,224 B | 3.712s | 59,168 KiB |
| Compact SQLite delta | 14,920,741 B | 12,017,504 B | 2.676s | 59,008 KiB |
| Compact repeat | 14,920,741 B | 12,017,504 B | 2.842s | 59,044 KiB |

Both SQLite variants have 10,420 changed case writes and 21,582 rows read; compact saves **28.76% logical checkpoint bytes vs bulk, 17.43% vs full delta**. Both SQL variants also observed 41,264 B schema WAL, excluded from per-transaction figure, and peak DB 311,296 B vs bulk peak snapshot 198,996 B. WAL measured file length before each cutoff checkpoint/truncate, not actual physical disk I/O; DB page rewriting not counted, so no evidence of physical write savings. Compact's logical savings do not make it faster than the bulk baseline: 2.676/2.842s vs 2.612s. Final per-seed DB sizes full 311,296/303,104 B, compact 311,296/294,912 B; modest storage gain. All source visits and canonical source bytes identical, 10,433/2,211,741. Full per-case data retained in original source tape and can be reconstructed, but compact snapshots omit resolved details except a state digest and identifiers. Policy changes that need resolved details require replay. Trust boundary: external expected root/digest from writer must remain trustworthy; no claim of adversarial storage immunity.

Audit 0.737s, peak 121,088 KiB. No power, cost, or external effects measured. Reuse old source/receipt digests, so scope is persistence implementation effect, not independent policy validation. Prefer bulk JSON for this small workload absent need for transactional access; SQLite is more promising as the number of updates per cutoff falls or retrieval becomes selective. Test language drift next, where closed templates are the largest remaining gap.

## Reproduce

[Protocol](../../docs/vendor-case-scoped-checkpoint-protocol.md), [manifest](source-manifest.json), [audit](audit.json). Registered 1676dfda9c0a828c9a62ff9cdfa54387216cebae; frozen e8ce1d02c18fcdc4d06733462346d9d0e6e9078b. Regenerate pinned X216 reference and visible stream per [X216](../X216-heldout-001/README.md).

```sh
python -m tools.x216_run /tmp/x216/ref/visible.json /tmp/x217/bulk checkpoint
python -m tools.x217_run /tmp/x216/ref/visible.json /tmp/x217/full full runs/X217-dev-001/source-manifest.json
python -m tools.x217_run /tmp/x216/ref/visible.json /tmp/x217/compact compact runs/X217-dev-001/source-manifest.json
python -m tools.x217_run /tmp/x216/ref/visible.json /tmp/x217/repeat compact runs/X217-dev-001/source-manifest.json
python -m tools.x217_audit /tmp/x216/ref /tmp/x217/bulk /tmp/x217/full /tmp/x217/compact /tmp/x217/repeat runs/X217-dev-001/source-manifest.json /tmp/x217/audit.json
```
