# X131: retain original source bytes and reconstruct durable text work

**Decision:** store exact original observations and full event inputs with authority, so a working state can be rebuilt without relying solely on model context or hash receipts. Content addressing reduced logical raw text bytes by 24.43%, but its physical SQLite archive was **19.29% larger** than a simple inline archive on these short records. Do not assume dedup improves storage cost; retain source verification and full replay regardless of encoding.

[Protocol](../../docs/source-byte-archive-protocol.md) · [Registration](preregistration.json) · [Runtime](../../runtime/evidence_archive.py) · [Independent summary](summary.json) · [Auditor correction](../../docs/source-byte-archive-audit-erratum.md).

311 genuine X127 source groups, 622 synthetic revision/goal scopes, 471 verified, 151 unavailable (158 recoverable missing/corrupt observations). Source/claim bytes retained exactly as received; absence is distinct from empty bytes. Source metadata links original annotation and revision identity but chronology is synthetic. Annotation oracle supplies the reviewer, no human or new semantic model inference. All 2,341 attempts replayed from archive only, including 463 cached acknowledgments, 156 duplicate assignment attempts under new IDs, two provenance conflicts, four prohibited direct publication attempts and 16 late/stale reviews. 156 dispatched tickets; 126 correct historical source-relative publications, 67 current; zero wrong by oracle, 14 reviewed insufficiencies, no stale effects.

| Archive metric | Inline | Distinct content |
|---|---:|---:|
| Claim/evidence logical bytes | 161,599 | 122,117 |
| Envelope logical bytes | 986,751 | 785,122 |
| Actual archive-only SQLite bytes | 1,380,352 | 1,646,592 |

2,633 distinct stored objects; full archive including materialized authority 2,629,632 bytes; reconstructed database same size. Physical storage includes metadata and index/page overhead; inline comparator preserves event order and original bytes but not content-address key/index. On this workload, simple inline is more compact physically, while content addressing offers explicit integrity identity. Larger repeated artifacts may change the tradeoff, untested.

## Independent verification and crash tests

Byte-exact address verification of all source objects/envelopes; independent source provenance reconstruction, all 2,341 journal attempts and authority projections checked, actual source-free reconstructed tables identical, physical inline and content-address stores independently joined. Full repeat deterministic receipt, all 12 child process exits before/after observation, assignment and completion recovered one authority effect with historical bytes and proper journal attempts preserved. Deliberate deletion/mutation of live source blocked result and standalone replay; four altered receipt controls rejected. All five preregistered gates pass. The audit-only same-ticket list/tuple bug was corrected without changing candidate or frozen fixture. 132 repository tests pass.
- Candidate 2.568s wall / 2.014s parent CPU / 27,032 KiB peak; repeat 2.617s / 2.084s / 27,328KiB; audit .552s / 44,400KiB. Child CPU/RSS not included, elapsed inclusive. No human cost, model inference or wall power.
- Deterministic receipt SHA-256: `5cbe2e42f6efd8ad1aeb5dcde6183b1dc67e13f5dc715e224fc78085b0838c05`.

This is exact retention of what was recorded, not accurate interpretation, perfect retrieval, durable external effect, authenticated review or proof of perfect memory. No public release of actual source text or original receipt contents.

```sh
python tools/source_byte_archive.py run PREPARED SCORES OUT
python tools/source_byte_archive.py run PREPARED SCORES REPEAT
python tools/source_byte_archive_audit.py PREPARED SCORES OUT REPEAT
python -m unittest discover -s tests -q
```

Next: compact inline/blob policy at measured byte/cost boundary and a usable local evidence workbench with current and historical retrieval, reviewer inbox and explicit missing-source status. Benchmark actual text work against simpler alternatives, including correction, revised goals and abstention.
