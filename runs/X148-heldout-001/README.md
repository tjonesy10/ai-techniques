# X148: native binary versus ternary on a new, balanced cohort

The stopped [X147](../X147-heldout-001/README.md) run motivated a new preregistered 24-case experiment. Both models finished without timeouts, then repeated in reverse model order. Excluded 1,252 previously used public BFCL IDs. Two releases verified by exact same pinned model hashes and runtime; no prompt selection, no external model calls, no tool execution.

| Result | Binary | Ternary |
|---|---:|---:|
| Relevant both-order exact | 3/12 | 12/12 |
| Irrelevant both-order rejection | 10/12 | 8/12 |
| Both-order correct across all | 13/24 | 20/24 |
| Order flips | 6 | 3 |
| Wrong agreed tool choices | 1 | 1 |
| File bytes | 248,302,272 | 490,163,968 |
| Peak process KiB, original | 1,389,624 | 1,626,560 |
| Whole run, original | 143.514 s | 121.045 s |
| Whole run, reverse-order repeat | 134.966 s | 146.297 s |
| Original elapsed per correct case | 11.04 s | 6.05 s |
| Repeat elapsed per correct case | 10.38 s | 7.31 s |

**Gate fails.** Binary retains only one quarter of ternary's relevant successes, missing both its absolute and relative utility floors. Its storage win (49.3%) and observed peak server RSS reduction (14.6%) do not compensate for selection failures in this task. Binary correctly rejects more irrelevant examples, but ternary still fails the absolute relevance-rejection target (8/12 vs target 10/12). Neither should independently authorize a tool call. The fixed lexical baseline got 9/12 relevant and 7/12 irrelevant correct, source order only.

CPU speed is not robust: binary was slower in the first trial, faster in the reversed-order repeat. Same prompt token count 8,042 in each original and repeat; no cached prompt tokens, no invalid labels or overlength prompts. Prefill dominated actual generation (114–139 s vs ~2.5–2.8 s on each arm). On both sequential trials, ternary had lower elapsed per correct case including errors and loading. Costs are for this workload, not throughput for long generation, not whole-system energy, and no bit-only causal claim. Actual peak process memory is not file bytes or total system RAM. Both repeat precisely on non-time receipt fields (prompt hashes, choices, targets, status, token and cache counts), but timing and memory vary.

Independent source and output audit verified 192 model decisions and rejected 24 deliberate corruptions. All outcome counts match reverse-order repeat; no independent model implementation replication. See [summary](summary.json), [case IDs](cases.json), and [preregistration](preregistration.json).

## Reproduction

Original [model preparation](../X147-heldout-001/README.md) and [pinned assets](../X147-heldout-001/assets.json) apply. Use six already-pinned source receipts and fresh output directories:
```sh
args=(/path/to/X136-assets /path/to/X136-receipt.json /path/to/X137-receipt.json /path/to/X138-general-receipt.json /path/to/X139-receipt.json /path/to/X142-dev-receipt.json /path/to/X142-test-receipt.json)
python -m tools.x148_run "${args[@]}" --cache /path/to/cache --out /path/to/binary --arm binary
python -m tools.x148_run "${args[@]}" --cache /path/to/cache --out /path/to/ternary --arm ternary
python -m tools.x148_audit "${args[@]}" /path/to/binary/receipt.json /path/to/ternary/receipt.json
```
Repeat in reverse order in new directories; rerun audit on all receipts. Do not redo the frozen case manifest. Next examine a text/document QA or exact memory task under the same native models, where model role is proposal and exact state remains external; compare simple rules and resource costs per accepted answer.
