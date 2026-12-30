# X511: shared aggregate refresh with a transactional revision journal

**All six preregistered gates passed** on a bounded development fixture. [Frozen protocol](../../docs/revision-journal-shared-aggregation-protocol.md), published before measurement at commit `4e7c4fa94affbad29ba4eec346a8a2470deb323a`. 24 fresh synthetic histories, 32 groups × 128 source rows, 64 report lines, 12 snapshots. Two reports initially share each group aggregate; direct baseline already computes once per group, not once per report. Each receipt binds the report selector and revision to a digest of the exact current ordered source rows, and reports count, amount sum, and lower median, or holds if any member is unavailable.

| Strategy | Exact receipts | Wrong releases/holds | Source rows read | Journal rows read | Group recomputations | Total CPU seconds |
|---|---:|---:|---:|---:|---:|---:|
| Direct shared full scan | 18,432 | 0 / 0 | 1,179,672 | 0 | 9,216 | 2.147645 |
| Journal + broad fallback | 18,432 | 0 / 0 | 245,739 | 1,128 | 1,920 | 0.632325 |

The journal cut source-row reads by 79.17%, group recomputations by 79.17%, and total CPU by 70.56% (3.40× faster, 34.31 vs 116.52 µs per exact receipt). It retains past group receipts only while the authoritative journal proves no relevant row changed. A member moving groups invalidates both groups; selector-only edits do not recompute any aggregate. Same-number revisions refresh the provenance. Reading all journal events still costs rows and CPU, and the baseline includes no journal maintenance. Full per-arm CPU includes fixture construction, initializing SQLite, source mutation and trigger writes, event acquisition, double digest generation/checking, shared aggregation and receipt construction, plus candidate final serialized journal/cache footprint. Both exclude writing raw receipt files. The actual report selector queries read 18,432 rows per arm, separate from source-entry counts. All work is in one process using in-memory SQLite, with no disk or network latency or actual authorization system.

| Stage | Direct CPU s | Journal CPU s | Journal source rows |
|---|---:|---:|---:|
| Initial | .1755 | .1705 | 98,304 |
| Equal-value revision | .1596 | .0088 | 3,072 |
| Revocation | .1621 | .0066 | 3,072 |
| Membership move | .1596 | .0111 | 6,144 |
| Selector only | .1715 | .0026 | 0 |
| Eight groups changed | .1643 | .0382 | 24,579 |
| Every group changed | .1619 | .1645 | 98,304 |
| No change | .1629 | .0028 | 0 |

Broad change does not benefit; the fixed full-scan fallback limits its cost. Repeat CPU 2.521777 vs .772184 s (3.27× faster), all receipt and event streams byte-identical. Shared whole-process peak RSS 28,296 KiB (repeat 28,120 KiB), not a per-arm comparison. Maximum serialized final cache 2,935 bytes, journal 715 bytes per seed (not database file size/live process memory); batch archive includes 288 trusted envelopes. These are bounded synthetic workloads selected before scoring, not independent production data, and the result does not imply the same improvement for cheap arithmetic (X510), a large write-heavy workload or a neural architecture.

## Verification boundary

The independent oracle updates its own row mapping rather than executing SQLite, recomputes the median through the standard library rather than the candidate index expression, and rebuilds every report and every event from full previous/current row differences. It shares the frozen fixture definition, not the data mutation, aggregation, or trigger code. Independently verified all 288 batches and 36,864 report receipts. All 1,776 applicable omitted/reordered/altered/forged/stale batch delivery controls rejected under the trusted digest premise. Explicitly constructing a stale report when dropping the revocation event produced 48 wrong releases. Three focused regression tests include a transaction rollback where both source update and journal row disappear, and rejection of a rehashed but noncontiguous sequence. Audit CPU 1.7564 s separately. These controls support trusted-transactional source and corrupt-transport assumptions. They do not authenticate a malicious database or a digest supplied by an untrusted sender; they do not prove the absence of missing triggers, crash-safe acknowledgement, source snapshot isolation under concurrency, or access authority. Cache and journal here are process-local; retention, durable checkpoints and independent permission verification remain untested.

[Primary timings](timing.json), [repeat timings](repeat-timing.json), [audit](audit.json), [actual journal batches](journal-batches.jsonl), [complete receipt stream manifest](receipt-manifest.json). Raw report streams reproduce from code; hashes and byte counts retained to avoid adding ~4 MB of generated data.

## Reproduction

```sh
python -m tools.x511_journal /tmp/x511-run
python -m tools.x511_journal /tmp/x511-repeat
python -m tools.x511_audit /tmp/x511-run /tmp/x511-repeat
python -m unittest discover -s tests -p test_x511_journal.py -v
sha256sum /tmp/x511-run/*.jsonl
```

Local adoption for this exact operating point: prefer group-local refresh plus broad fallback for repeated expensive provenance-bound aggregates under the trusted source journal. Next test stronger baseline using a transactional dirty-group-set (no full event history), and independently crash-safe checkpoint/cursor coherence: the worker must never advance the journal cursor without the corresponding cache, and source identity/authority must be separately bound. Then use actual revision histories and explore compiled weight-space semantics only where the neural implementation provides a measured advantage.

Repository checks: corpus 4,436 records, preregistrations, 61 pinned resources, Markdown links, findings/frontier/site generation and checks, and diff check all passed. Full pinned dependency regression ran 544 tests, 543 passed and one optional test skipped; all three focused tests passed.
