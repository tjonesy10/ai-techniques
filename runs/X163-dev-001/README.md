# X163: checked text interface to the research ledger

**All registered gates passed on controlled synthetic phrases over 297 real frontier points.** This is a deterministic restricted grammar, not a general language-model evaluation. Both policies share the checked claim compiler; they differ in whether unclear intent is guessed.

| Case | Strict exact | Greedy exact | Greedy wrong releases |
|---|---:|---:|---:|
| Explicit point IDs | 32/32 | 32/32 | 0 |
| Scoped quoted aliases | 32/32 | 32/32 | 0 |
| Ambiguous aliases | 32/32 | 0/32 | 32 |
| Unknown references | 16/16 | 16/16 | 0 |
| Incompatible points | 16/16 | 16/16 | 0 |
| Unsupported or ambiguous operation | 16/16 | 0/16 | 16 |

Strict provides all 64 valid checked results, returns all candidates for 32 ambiguous aliases, and releases no number in the 80 nonready cases. Greedy releases 48 numbers with unconfirmed intent despite the very same arithmetic and provenance compiler. Correct math is insufficient when the reference or requested operation is wrong.

The independent scorer recomputed source digests, comparison boundaries, ordered references, Decimal arithmetic, units, and rendered statements for all 288 receipts. Six altered receipts were rejected; repeated receipts were byte-identical. First-run strict query-loop time 13.74 ms, greedy 13.01 ms, repeat 13.75 and 14.42 ms, respectively. Process peak RSS 13,792 KiB, including fixture/source; this does not measure power or individual policy memory.

## Reproduce

From the root:
```sh
python tools/x163_run.py --make-plan
python tools/x163_run.py
python tools/x163_run.py --repeat
python tools/x163_audit.py
python -m unittest discover -s tests -q
python -m tools.research_query data/frontier_points.jsonl 'What is the quality value for FP-X18-word?'
python -m tools.research_query data/frontier_points.jsonl 'Does FP-X18-word dominate FP-X18-wordchar?'
```

The [protocol](../../docs/research-text-query-adapter-protocol.md), [plan](plan.json), [source manifest](source-manifest.json), [audit](audit.json) and compressed receipts preserve the boundary. The aliases are actual records, but phrasing and expected intents were designed for the grammar, not collected from independent users. Not a proof of arbitrary paraphrase understanding or real-world claim truth. The CLI does not act on external systems. Next: assess fresh separately authored paraphrases and adversarial semantic shifts, then integrate a read-only interactive adapter with persistent dependency-aware invalidation.
