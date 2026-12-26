# X140: hierarchical retrieval must earn its cost

On 36 unused LongMemEval questions (12 each temporal, multi-session and knowledge-update; 1,707 session occurrences), the cheapest exact query method was simple inverted postings, not hierarchical routing. The exact hierarchy passes its correctness gate, but not its work gate. Both approximate methods fail their combined acceptance gates.

| Method | Mean recall@5 | All evidence@5 | All evidence@10 | Full leaf scores | Query lookup/work operations |
|---|---:|---:|---:|---:|---:|
| Flat scan | .8824 | 27/36 | 30/36 | 1,707 | 22,866 |
| Flat postings | .8824 | 27/36 | 30/36 | 1,707 (including zero scores) | 10,548 |
| Chronological gist | .3852 | 5/36 | 5/36 | 565 | 10,629 |
| Exact bounded group search | .8824 | 27/36 | 30/36 | 1,675 | 25,568 |
| Gist + prefix source fallback | .8259 | 26/36 | 28/36 | 652 | 34,606 |

Exact parent-max bound preserved every top10, but pruned just 32 leaves and used 11.8% more query lookups than scan. Sparse postings required 53.9% fewer. The gist parent route excluded 60% of gold session evidence before final ranking (mean candidate recall .4); inexpensive raw prefix fallback recovered candidate recall to .8639, but narrowly missed the registered .05 recall tolerance and increased actual lookup operations. It is not enough to count full leaf evaluations only.

All query time is small; candidate direct scan 16.1ms (repeat 6.86ms), postings 3.59ms (repeat 3.65ms), bounded 6.85ms (repeat 7.14ms) across 36. Group index build ~369ms including both gist and exact bounds, postings ~162ms. Base token/index build ~819ms. Additional group bound entries 513,139 versus 792,239 leaf postings; gist summaries 10,980 entries. Summary includes modeled same-history reuse break-even, not directly measured repeated production traffic. Candidate 7.378s including dataset parse, peak 2,464,052 KiB; audit 6.284s independently verifies all 36 and rejects six corruptions. Repeat exact at 5.957s. No watts.

**Decision:** retain sparse flat postings for this scale and workload; hierarchy may still matter when semantic groups improve routing or when the history is much larger, or for consolidating memories. Test with a cheap exact fallback, compare indexing/update and whole-task costs. Evidence session recall is not semantic answer correctness. This chronological lexical hierarchy is not a reproduction of H-Mem+, RAPTOR or a learned semantic tree.

## Reproduce

See [protocol](../../docs/hierarchical-retrieval-protocol.md), [preregistration](preregistration.json), [summary](summary.json). Use pinned LongMemEval source and prior X113/X114/X118 receipts; no raw history, query or answer text redistributed.

```bash
args=(/tmp/x113-assets/longmemeval_s_cleaned.json /tmp/x113-results/receipt.json /tmp/x114-out/135M.jsonl /tmp/x118-out/receipt.jsonl)
python -m tools.x140_run "${args[@]}" /tmp/x140-out
python -m tools.x140_audit "${args[@]}" /tmp/x140-out
python -m tools.x140_run "${args[@]}" /tmp/x140-repeat
cmp /tmp/x140-out/receipt.json /tmp/x140-repeat/receipt.json
```
