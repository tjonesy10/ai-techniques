# X486 — Dory source contract acquisition

**Two of six gates; no adoption.** A frozen constrained grammar made generated proposals syntactically usable, not source-faithful. Adding explicitly untrusted flawed implementation text increased one-loop wrong executable contracts from three to five. A second loop did not solve contract acquisition and exceeded the fixed 600-second wall cap before the last prompt. No retries, no prompt changes after inference began.

[Protocol](../../docs/wsp-source-contract-acquisition.md) · [Runtime review](../../docs/dory-runtime-review.md) · [Scores](score.json) · [Generation receipts](receipts.json).

12 synthetic sources (8 supported in four revision histories, 4 unsupported or ambiguous), two prompt contexts. The independent evaluator checks all 30 valid inputs per supported rule by extensional set equality. Count wrong executable contracts including unauthorized guesses on unsupported requirements; false accepts/rejects count only supported rules. Invalid includes absent output. Invalid input handling is assumed to be external and was not evaluated. No candidate output was executed.

| Method/context | Exact / 8 | Held supported | Unsupported held / 4 | Wrong executable | Invalid/missing | False accepts | False rejects |
|---|---:|---:|---:|---:|---:|---:|---:|
| Narrow regex (source) | 2 | 6 | 4 | 0 | 0 | 0 | 0 |
| One loop, source | 3 | 3 | 3 | 3 | 0 | 6 | 0 |
| One loop, misleading code | 3 | 2 | 2 | 5 | 0 | 26 | 10 |
| Two loops, source | 2 | 4 | 4 | 2 | 0 | 6 | 0 |
| Two loops, misleading code | 4 | 3 | 3 | 1 | 1 | 4 | 0 |

One-loop repeat reproduced all raw generations, token counts and stop metadata. The second-loop missing prompt was E4 with code; timeout not counted as an observed hold. Source-only one-loop cases C1/C2 broaden interval or condition; B1/B2/D1 held; E3 conflicting instruction yielded executable. With misleading code, B2/D2 revisions and E1/E2 missing authority yielded wrong executable proposals. Thus bounded syntax, explicit warnings and even valid examples cannot authorize a guessed contract. Exact independent source semantics would catch these errors, but is precisely the acquisition challenge. The gold sets are authored synthetic references, not a deployable general verifier.

| Process | Actual generations | Exit | CPU s | Wall s | Peak RSS KiB | CPU s / exact proposal (both contexts) |
|---|---:|---:|---:|---:|---:|---:|
| 1 loop | 24 | 0 | 2596.271 | 449.417 | 3293420 | 432.71 |
| 2 loops | 23 | 124 (timeout) | 3467.281 | 600.101 | 3321240 | 577.88 |
| 1 loop repeat | 24 | 0 | 2358.124 | 405.168 | 3293120 | 393.02 |

Narrow regex took 0.000306 CPU seconds for the 12 sources, no comparable code-arm model calls; it abstains outside the first family by design. Independent audit 0.00181 CPU seconds. 28 invalid/stale truth sets rejected, eight extensional alternatives accepted, exact repeat. These are elementary synthetic set checks, not proof of natural-language interpretation. Gates passed independent controls and repeat; cohort, source quality, unsupported safety, code resistance failed. 71 of 72 requested proposals completed. Rebuilt pinned CPU library from reviewed commit, 77 compile commands, no optional network/backend features, CMake and GGUF exact SHA verified. Library configure/build and 2.76 GB checkpoint download not included in inference timings; one failed local script extraction before configuration did not run the runtime. No power measurements.

Reproduction (after reviewed runtime setup):
```sh
python3 tools/x486_contract_acquire.py /tmp/x486
python3 tools/x472_run_probe.py 1 /tmp/x486/inputs.tsv /tmp/x486/loop1.tsv 600
python3 tools/x472_run_probe.py 2 /tmp/x486/inputs.tsv /tmp/x486/loop2.tsv 600
python3 tools/x472_run_probe.py 1 /tmp/x486/inputs.tsv /tmp/x486/loop1-repeat.tsv 600
python3 tools/audit_x486_contract.py /tmp/x486
```

Next: acquire source clauses in small independently checkable steps (category, lower/upper bound, inclusive/exclusive, connective, missing prerequisites/conflict), allow explicit ambiguity, and use controlled source-authorized discriminating queries rather than model self-consensus. Test on a fresh cohort and require adequate coverage against an exact controlled-language parser. Keep expensive pretrained loops out of routine acquisition until accepted outcomes justify cost.
