# X306: combining cheap field checks and Dory role binding — fallback passes bounded gate

[Protocol](../../docs/api-bank-role-binding-protocol.md) · [Frozen fixture](../../benchmarks/api-bank-role-binding/README.md). 24 stable-hash cases from 84 length-eligible, among X305's 89 same-type swaps. 96 actual pinned Dory2.0-4B Q4 one-loop CPU forwards, direct and source field descriptions, opposite order. This is a matched follow-up on prior deterministic evaluation, not a new independent transfer test. Gold/swap candidate plus BOTH/NEITHER; a matching non-BOTH/non-NEITHER choice across both presentations releases a proposal in this offline diagnostic.

| Policy | Correct annotation /24 | Wrong swap /24 | Held /24 | CPU s | CPU s/correct |
|---|---:|---:|---:|---:|---:|
| X305 anchored field cue alone | 5 | 0 | 19 | .00095 | .00019 |
| Dory direct | 15 | 0 | 9 | 955.85 | 63.72 |
| Dory + source field descriptions | 16 | 0 | 8 | 1024.77 | 64.05 |
| Anchor first, enhanced Dory on the 19 held cases | 19 | 0 | 5 | 852.36 | 44.86 |

Enhanced-only fails 2/3 of its adoption gates: adds one, not three correct; CPU/correct slightly higher. Anchor-first fallback passes all five registered gates. It preserves the cheap anchor decisions and uses 16.8% less scoring CPU than enhanced Dory alone, yielding 29.96% less CPU per correct annotation release. It is a replayed routing policy on actually measured independent forwards, not a separately timed adaptive model process; running only the fallback would require 38 enhanced presentations rather than 48. Measured full model process (all 96 forwards) 343.63 wall s, 1984.90 CPU s, peak RSS 3,330,488 KiB. Direct/enhanced 12,396/14,002 tokens; fallback replay 11,632. Weights and runtime restored earlier X304; no double-counting or power inference. Anchor policy CPU excludes source parsing.

This is positive preliminary evidence that cheap source-role rules can complement a small frozen model on **one narrow, forced-choice, supplied-candidate task**. Five of 24 still held, zero observed wrong does not imply safe deployment. Gold annotation and swapped call are provided as options; not natural-language argument generation, not general tool execution, nor independent semantic proof for every swap. Next replicate unchanged on Inkling, then test disjoint groups, more realistic candidate sets and source-backed semantic role decisions. Do not tune on these cases. Audit 96 original source labels, raw readouts, 48 opposite-order pairs and 96 policy decisions; corrupt a copied label and reject. No raw dialogue or argument values published; no actual calls or power.

[Report](report.json) · [Audit](audit.json) · [Policies](policy-rows.jsonl) · [Readouts](dory1.tsv)
