# X396: contextual ranking transfer

**6/7 gates, no adoption.** After excluding 24 conservative previous-continuation candidates and 5 ineligible questions, 127 single-session LongMemEval-S questions remain from 156. This question/type split is different from prior QA tests; prior continuation selection exclusions are conservative, not exact membership, and distractor sessions can overlap. [Protocol](../../docs/longmemeval-neighbor-propagation.md) | [source](../../benchmarks/longmemeval/x396-source.json). Frozen remote commit 5b4c3ddaaa5895b5075821f5c46ea175a0449e98. Raw source remains local.

| Arm | Complete session reference | Total serialized bytes | Index, query, pack CPU seconds |
|---|---:|---:|---:|
| Session BM25 | 89/127 (70.08%) | 2,000,636 | 6.969 |
| Max-turn BM25 | 90/127 (70.87%) | 2,003,301 | 9.277 |
| Neighbor propagation | 90/127 (70.87%) | 2,006,550 | 8.224 |

All 127 questions have one unique gold session ID, so micro recall equals complete coverage. Candidate improves zero points over max-turn baseline, below registered +3pp gate; CPU 1.18x flat session and .89x turn (single run, not evidence of a speedup over the simpler equivalent index). Flat session CPU per complete .0783s vs neighbor .0914s. All packets obey 16,384 actual JSON bytes and five unique session IDs. Independent audit verified all 381 packets and rejected three corrupted receipts. Shared parse and packet preparation 3.278 CPU s; whole process 28.201 CPU / 28.215 wall s, combined peak RSS 2,479,996 KiB (full JSON resident, no per-arm RAM or energy measurement).

| Question stratum | N | Session | Turn | Neighbor |
|---|---:|---:|---:|---:|
| User | 54 | 37 | 37 | 37 |
| Assistant | 50 | 50 | 50 | 50 |
| Preference | 23 | 2 | 3 | 3 |

Preference questions expose a different problem: matching a source about preferences from a query that may not repeat its wording. The cheapest baseline remains competitive; merely propagating adjacent scores doesn't address semantic mismatch. Next test preference-aware lightweight semantic retrieval on an independently sourced preference dataset, compare against simple lexical and query expansion, with source-grounded evidence and byte cap. Do not claim answer correctness from evidence IDs. All scored questions now development; 127 is a single-source cohort, not a transfer claim across languages or real private memories.
