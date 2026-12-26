# X234: fresh task transfer of conservative complete-message recovery

**4/4 recovery gates; 3/3 strict baseline gates.** Sixteen distinct public traces across the eight remaining task IDs, two model labels per task. Disjoint from X230/X232 and the schema development trace. Selected and pinned before analysis; source contents not used for tuning. Unchanged X232 and X233 scoring, with just the baseline path adapted.

| Metric | Strict full JSON | Conservative prefix |
|---|---:|---:|
| Strict observable exposure / 164 | 66 | 120 |
| Exact text exposure / 164 | 79 | 140 |
| Recovered complete messages from previously unparseable calls | 0 | 1,491 |
| Previously exposed events lost or delayed | — | 0 |
| Previously unconfirmed events recovered / 98 | — | 54 (55.1%) |

Two confirmed events have an earlier observable read in the recovered trace. All 1,014 complete parses preserved; 1,016/1,016 artificial cuts match exactly, including 127 intact objects. All 164 indexed/direct match outcomes agree, six malformed recovery controls rejected, six independent baseline controls rejected. No strict regressions. Recovery local analysis 0.301s including artificial cuts and paired baseline matching; baseline 0.100s separately. Peak RSS 22996 KiB for recovery. Source downloads not included in those measurements; no power measured. Counts are source-trace evidence, not agent comprehension, authentication, or task success. Remaining 44 unconfirmed cannot be assumed unseen. X233 same-source result independently transfers to this disjoint task split; both are from one publisher and two model families.

[Protocol](../../docs/cooperation-fresh-truncation-transfer-protocol.md) · [source manifest](source-manifest.json) · [strict baseline](baseline-audit.json) · [recovery manifest](recovery-manifest.json) · [audit](audit.json).

Registered c1fbf7e0014825facbe45a2e96c480f9353a5c1c; frozen adapter e2982ece1e0e4d9b8343a890f04502034b182cc4; sources pinned 039efc9180f0e11ec952c4fb28c879b742454d68.

After downloading verified sources to /tmp/x234-local/source, reproduce (baseline audit contains measured timings and therefore needs its SHA256 refreshed in the recovery manifest for a fresh execution, without changing the source hashes):
```sh
python -m tools.x232_run /tmp/x234-local/source runs/X234-heldout-001/source-manifest.json /tmp/x234-baseline.json
python -m tools.x234_run /tmp/x234-local/source runs/X234-heldout-001/recovery-manifest.json /tmp/x234-audit.json
python -m tools.x234_check /tmp/x234-audit.json
```

Next: independently annotated semantic ask/wait/tell obligations, not exposure-as-knowledge.
