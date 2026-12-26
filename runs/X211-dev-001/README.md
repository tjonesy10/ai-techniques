# X211: observed vendor case memory with source-bound replay

**4/4 gates after a recorded implementation correction.** Three independently authored public Vendor Onboarding event tapes, 42 report cutoffs and 2,127 case-report contexts. The verified per-case index returned the exact observed-source projection on all 10,635 clean/fault-injected queries (five variants per case). Unverified indexed memory was correct on 2,127 clean queries and wrong on all 8,508 corrupt inputs. Every corrupted index fell back to a full authorized prefix scan; no clean fallback. No hidden follow-up records ingested. This is typed observation memory, not full policy reasoning or an actual agent benchmark.

| Condition, each 2,127 queries | Unverified correct | Verified correct | Verified fallback | Verified source rows | Verified source bytes |
|---|---:|---:|---:|---:|---:|
| clean | 2,127 | 2,127 | 0 | 8,344 | 2,240,230 |
| stale | 0 | 2,127 | 2,127 | 620,555 | 166,885,710 |
| mutated | 0 | 2,127 | 2,127 | 622,682 | 167,476,347 |
| alien | 0 | 2,127 | 2,127 | 622,682 | 167,428,095 |
| duplicate | 0 | 2,127 | 2,127 | 624,809 | 168,032,952 |

Full global prefix scans for each condition: 614,338 rows / 165,219,101 canonical bytes. Clean indexed verification uses 8,344 rows / 2,240,230 bytes, **98.64% and 98.64% less**. Including four artificial all-fault conditions, verified total bytes 672,063,334 vs 826,095,505 (18.65% lower), not a predicted real-world fault rate. Each fault can cost slightly more than direct full replay. These counts model logical source rows/bytes fetched/scanned per query, not number of Python object reads or physical disk traffic; hashing and projection can each process the same fetched row.

One-time ingestion across three tapes: 1,568 observed real input rows, 423,015 canonical bytes. Largest logical index payload 157,620 B, plus up to 4,182 B serialized case-key/head-digest payload; actual Python object/storage overhead not measured separately. The index, immutable source log and independently maintained trusted per-case digest have different integrity roles; if the authority itself is corrupted this experiment provides no guarantee. No cryptographic defense against simultaneous compromise of source and digest. Hash equality establishes source identity, not interpretation or latent memory correctness.

Worker wall 1.295/1.395s, first peak RSS 45,820 KiB; all policies measured jointly. Independent raw-prefix audit 13.127s, 10,635 row receipts / 31,905 policy outcomes, six deliberately corrupted receipts rejected, byte-exact repeats. Initial audit (row 34) caught inconsistent treatment of out-of-order injected alien events: generator used presentation order vs verifier greatest source sequence. Preserved **both original attempts** (1.222/1.325s) and exact initial receipt hashes in [failure](initial-audit-failure.json); corrected both to select chronological source sequence as preregistered, no gate or intervention changes. No raw source redistribution.

## Reproduce

Dataset [source pins](source-manifest.json), [protocol](../../docs/vendor-case-source-replay-protocol.md), [audit](audit.json), [timing](timing.json). Registration ae2ef16750988bf72f963d80957d1198a62edf8d, original implementation 0cbdcedc12d2f28542b6c59fc2c8defe857dfa1d, corrected implementation 4bdf0350904b04c7fe34a4ab5ac6ae8e6f912cf4. Obtain pinned dataset files in the source directory; no upstream code execution.

```bash
python -m tools.x211_run /path/to/vo-tapes /tmp/x211/first
python -m tools.x211_run /path/to/vo-tapes /tmp/x211/repeat
python -m tools.x211_audit /path/to/vo-tapes /tmp/x211/first /tmp/x211/repeat /tmp/x211/audit.json
```

Next: use the policy to predict proactive due follow-ups independently of publisher hidden follow-up markers, and score event identity/timing with source-bound inputs, before any action execution. Do not infer actual agent performance from this controlled index test.
