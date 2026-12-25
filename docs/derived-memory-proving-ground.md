# X64 derived memory invalidation

A permanent memory store can preserve observations and still return wrong derived facts if an agent reuses cached conclusions after underlying state changes. Whole-database invalidation is safe but can repeat needless work. Tracking only rows that were read misses newly qualifying rows, notably an insert or a row entering a filter. Compare exact declared predicate footprints with row-only and global revision invalidation.

Two generated mixes, seeds 6401 and 6402. 256 initial integer-valued rows across eight groups; 45 views = nine scopes (eight groups + all) × count, sum, min, max, sorted bag of selected values. Each of 160 mutation batches edits one row (sparse) or eight (broad). Mutations cycle insertion, deletion, moving groups, payload changes and irrelevant metadata edits. Every batch requests 24 distinct views, seeded fixed order, after applying all edits. Stable row IDs, monotonically increasing source revision, no external effects. Compare:
- no cache/full scans;
- lazy global invalidation on every batch;
- row-ID read-set cache (negative control; fails phantom rows);
- scan-all exact predicate invalidation;
- indexed exact invalidation: candidate views for old/new group and all-group scope, then compare old/new contribution. Count depends on membership not payload; other views conservatively depend on each value, even when an aggregate would not change.

Recompute only dirty requested views from the current source; compare same task sequence. Count source row examinations, invalidation candidate checks, and measured local per-policy elapsed. Distinguish latest answer validated under footprint from original computation revision; report cache storage in canonical serialized bytes. Independent SQLite reference replays every source mutation and executes bound SELECT, records result hashes and revisions; audit every policy receipt and corrupt controls. Fixture and policy code frozen before run. Scope: trusted in-process source feed with complete before/after change data, integer schema, deterministic views, no arbitrary SQL, no untracked edits, no concurrent transactions or disk recovery claims. No energy or currency measurement.
