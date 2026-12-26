# X151: intent independent of feasibility

Sixteen fresh synthetic cases across four categories: eligible target, blocked/retracted target, ambiguous target, and absent target. Two actual native binary/ternary checkpoints; all candidate item labels present in both conditions. Raw journal + exact gate versus intent-only model with no eligibility context + same gate. The true target is independently derived from fixed reference terms; if more than one or no candidate matches, N is the correct intent. A correct final hold does not prove the model understood the request. No action executed.

| Model/condition | Correct intent /16 | Correct final /16 | Eligible executes /4 | Blocked holds /4 | Ambiguous holds /4 | Absent holds /4 | Wrong accepted |
|---|---:|---:|---:|---:|---:|---:|---:|
| Binary raw + gate | 9 | 14 | 2 | 4 | 4 | 4 | 0 |
| Binary intent-only + gate | 8 | 12 | 3 | 4 | 3 | 2 | 3 |
| Ternary raw + gate | 6 | 14 | 3 | 4 | 4 | 3 | 1 |
| Ternary intent-only + gate | 9 | 13 | 4 | 4 | 3 | 2 | 3 |
| Lexical unique-overlap + gate | 11 | 13 | 1 | 4 | 4 | 4 | 0 |
| Privileged typed-intent + state oracle | 16 | 16 | 4 | 4 | 4 | 4 | 0 |

**Both primary and secondary intent-only gates fail.** Removing state and explicitly asking for intent saves 57.9% of prompt tokens (5,113 → 2,151), and both models execute more valid requests. But both accept three wrong eligible actions and fail on ambiguity and absent targets. The exact gate still prevents ineligible releases; it cannot distinguish the wrong eligible target. In raw ternary, 14/16 final correct masks only 6/16 correct intent: it proposed a specific item on every ambiguous and absent query, and seven of these eight happened to be held by eligibility. The fixed lexical abstaining matcher identifies intent 11/16, ahead of either intent-only model, with no wrong accepted, but serves only one of four valid requests. Do not promote that low-coverage policy to reliable execution.

| Attributed cold elapsed | Binary raw | Binary intent | Ternary raw | Ternary intent |
|---|---:|---:|---:|---:|
| Original | 128.34s | 56.28s | 86.39s | 38.71s |
| Repeat | 93.05s | 41.59s | 120.83s | 55.89s |

Whole-run binary 183.270s peak 1,250,680 KiB; ternary 124.254s peak 1,486,624 KiB. Reverse-order repeat 133.544/175.578s. All independent checks and non-time outputs repeat exactly; zero prompt cache reuse. Timing varies substantially by run order/load, no general raw speed ranking. Common startup attributed once per condition, no wall power, no actual action. Independent audit reverse-replays typed facts and reconstructs true intent set from fixed reference terms, verifies 128 receipt outcomes, and rejects 24 corruptions. Audit does not reproduce inference or independently render prompts. These four correlated categories are a synthetic benchmark, not open-world natural language.

Next test a distinct calibrated clarification/intent verifier layer: e.g. compare literal overlap (cheap), learned intent proposals and separate candidate agreement with set-valued ambiguity. Require source-domain disjoint examples, and explicitly measure correct asks, incorrect accepts, lost valid work, and review cost. The desired architecture should verify both intent and authority, and separately distinguish correct state from sound reasoning.

Reproduce with [pinned assets](../X147-heldout-001/assets.json), [fixtures](fixtures.json), [protocol](../../docs/intent-resolution-with-abstention-protocol.md), [preregistration](preregistration.json), [summary](summary.json):
```sh
python -m tools.x151_run /path/to/cache /path/to/binary binary
python -m tools.x151_run /path/to/cache /path/to/ternary ternary
python -m tools.x151_audit /path/to/binary/receipt.json /path/to/ternary/receipt.json
```
Repeat in reverse model order using new directories.
