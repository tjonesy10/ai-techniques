# X490: Dory prose-only contract paths

**Result: no adoption; 0/6 frozen gates.** Actual frozen Dory2.0-4B Q4_K_M, one loop, 54 of 60 requested constrained generations before the 900-second limit. Independent reference transcription and raw recount passed, including all 54 generated outputs and 240 structural decoder corruptions. The model could not reliably acquire even the direct contract, so history-specific failure conditional on direct competence is undefined.

| Arm | Requested | Generated | Exact contracts | Correct slots | Wrong filled slots | Known slots held |
|---|---:|---:|---:|---:|---:|---:|
| Full history | 35 | 31 | 1 | 39/119 | 42 | 25 |
| Latest only (matched subset) | 15 | 15 | 0 | 16/51 | 21 | 14 |
| A/B flipped direct and reverse | 10 | 8 | 0 | 10/34 | 9 | 8 |
| Literal explicit clauses | 35 | 35 | 30 | 114/119 | 5 | 0 |

Missing generations are not correct or deliberate holds. Of the 10 missing/conflicting cases, five explicitly unknown slots were filled (one conflict case never completed); two full-history proposals were fully specified and wrong. No fully specified full-history contract was exactly correct: the single success was a conflict case requiring a hold. All 15 matched histories had zero exact outputs in either model arm. No family passed direct in both label orders; no decoded agreement on ten requested flip pairs (two missing).

Dominant output pattern: 27 outputs were A,B,H and 22 were A,B,H,A, **49/54** emitted rows. Other five: A,B,A (3) and A,A,H (2). Constrained JSON syntax is not semantic competence. This could reflect the checkpoint, one-loop budget, raw prompt template, or grammar order; the experiment does not isolate which. The literal comparator is deliberately favorable on authored clause strings and misses cancellation in all five families; not a general language parser. No output authorizes a real change.

## Resource boundary

Model child process: 5,222.904 CPU seconds, 900.200 wall seconds, peak 3,353,132 KiB RSS including load, completed attempts and interrupted attempt. Completed rows: 5,207.856 CPU seconds, 10,081 prompt tokens and 663 generated tokens. Load receipt 2.872 CPU / 2.879 wall seconds. Full arm 3,065.275 completed CPU seconds, 6,167 prompt and 382 generated tokens; no fully specified correct executable contract, so CPU per accepted executable contract undefined. Literal matcher 0.000510 CPU seconds excluding prior clause index construction. Not an equal-quality efficiency ratio. Setup: re-fetched exact reviewed fork and parent, same 35-file diff, verified official CMake archive (64,009,719 bytes), inspected 8,748 entries, checked 77 compile commands, CPU-only library and probe linked; checkpoint 2,763,124,960 bytes SHA256 verified. Download 165 seconds per curl receipt; setup CPU/RSS, source review and preparation costs not measured. No paid compute or wall-power inference.

## Method and audit

[Protocol](../../docs/wsp-prose-contract-path-protocol.md) frozen before run, [case files](../../fixtures/x490/cases.json) independently recounted by [audit](../../tools/audit_x490.py). These 35 authored histories and counterfactuals are based on X489's five previously reviewed public PR families, not actual amendment conversations, independent human labels or fresh external transfer. Before freezing, inspection caught two split histories whose first turn included two clauses; missing/conflicting variants corrected to split only the first sentence. No generation occurred until corrected freeze reached main. Only prose and semantic options supplied to model; no gold events, reference or tools. Six missing rows retained. No repeat or tuning.

Reproduction after [reviewed Dory CPU setup](../../docs/dory-runtime-review.md):

```sh
python3 tools/x490_prepare.py
python3 tools/x472_run_probe.py 1 runs/X490-heldout-001/inputs.tsv /tmp/x490.tsv 900
# retain timeout exit 124 and all emitted rows
python3 tools/x490_score.py /tmp/x490.tsv > /tmp/x490-score.json
python3 tools/audit_x490.py /tmp/x490-score.json
```

Next: establish direct competence using single-slot semantic proposals with named alternatives or independent external change labels. Do not repeat generic full-contract prompts or increase loop depth merely to improve a score. Exact source-bound programs remain authoritative; no neural writes or compilation from these proposals.
