# X542: interleaved exact-row snapshot memo

X541 grouped all turns by document, favoring one-entry reuse. Replay the same
retrospective 24-document ConvFinQA bank and two revisions, with all independent
arithmetic, mutation, authorization, sibling and process-exit checks unchanged.
Interleave one turn per document in round-robin, then four consecutive turns
per document. Both forward and reverse document/turn/arm order. Compare no
memo (single verified snapshot per transaction) versus exact-row LRU capacity
1, 4, 24. Every capacity re-reads both complete rows in the transaction,
validates misses fully, admits only successful reconstruction, and never
caches grants or receipt/contract validation. Cache is local to one process,
not a persisted trust record. All arms have four fixed cold-cache events
after 48, 96, 144, 192 completed turns (cache clear, not real parent exit).
Actual before/after transaction exits remain two per document.

Bound cache by 256 KiB of serialized payload (UTF-8 field bytes plus canonical
serialized decoded cells/version/digest). This proxy deliberately excludes
Python container/allocator overhead; report peak payload, not resident RAM.
Keep all DBs through each replay and report aggregate closed DB file bytes.
Count full parent plus child CPU, wall, installation, verification, retries,
cleanup, cold-cache resets; common cohort preparation excluded. Parent cache
counters exclude child updates. No new label or independent semantic claim.

Six gates: 24 selected/1490 screened; identical X540 digest and counters;
48 real exits, 98 stale holds and 74 unaffected sibling reads per replay;
432 corruption holds and 72 restores per capacity (X541 isolated direct
storage mutations); matching DB bytes, four resets and <180s per replay;
all cache payload peaks <=256 KiB. Separate cost adoption per capacity:
>=15% lower total CPU than no memo in **all four** schedule/direction
combinations. No production or peak RSS claim. No actual model or power
measurement. Don't adjust capacities, schedule or threshold after scoring.
