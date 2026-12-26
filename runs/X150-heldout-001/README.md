# X150: intent before authority, factorial separation

New 12 synthetic work-state cases: four novel work categories, each eligible, blocked, or retracted. Two actual pinned native Bonsai variants, complete 2×2 evidence/candidate factorial, rotating condition order by case. Every proposal passes through the same exact eligibility gate. The candidates and outputs are fictional; no action executed. The direct test isolates whether hiding ineligible candidates causes wrong intent, and whether current-state compression is beneficial even when all intent candidates remain.

| Model and condition | Correct /12 | Executes /4 | Holds /8 | Wrong accepted | Tokens | Attributed cold seconds |
|---|---:|---:|---:|---:|---:|---:|
| Binary raw-all | 11 | 3 | 8 | 0 | 4,170 | 68.32 |
| Binary raw-filtered | 8 | 2 | 6 | 2 | 3,855 | 60.54 |
| Binary projected-all | 9 | 2 | 7 | 1 | 2,917 | 47.95 |
| Binary projected-filtered | 7 | 0 | 7 | 2 | 2,602 | 42.26 |
| Ternary raw-all | 6 | 1 | 5 | 5 | 4,170 | 64.14 |
| Ternary raw-filtered | 2 | 2 | 0 | 10 | 3,855 | 56.75 |
| Ternary projected-all | 6 | 2 | 4 | 6 | 2,917 | 44.35 |
| Ternary projected-filtered | 2 | 2 | 0 | 10 | 2,602 | 39.95 |

**Both primary projection gates fail.** Removing options reduces correctness in both models with both evidence forms: binary drops 3 with raw and 2 with projection; ternary drops 4 in each. Keeping all candidates avoids that specific loss, but state compression itself still reduces binary correctness by 2; ternary total ties while wrong accepted grows from 5 to 6. The 30.0% measured prompt-token reduction and faster processing cannot compensate under the preregistered quality floors. All model arms have zero ineligible releases and invalid generations; this does not imply correct intent. The fixed lexical gate scores 3/12 (1/4 execute, 2/8 hold) and privileged typed-goal oracle 12/12 (not same natural-language inputs).

The raw-gated binary (11/12) beats ternary (6/12), the opposite ranking from X149 where binary raw+gate got 8/12 and ternary 12/12. Thus even within structurally similar tasks, the better model can change with the language/domain. Do not route based on a single calibration task. Preserve exact intent candidates and clarify uncertainty; do not infer capability from parameter bits. The best observed new arm still holds one valid request and does not prove transfer.

Original whole model runs binary 215.161s peak 1,311,244 KiB, ternary 201.730s peak 1,546,828 KiB; reverse-order repeat 230.009s peak 1,311,476 KiB and 229.189s peak 1,547,700 KiB. All arms repeated decisions and non-time fields exactly. No cache reuse, wall power or actual external execution. Attributed elapsed includes common startup once per condition; formatting/template/tokenization, generation and gate work included. Time variation and bounds retained in [summary](summary.json). Independent reverse-scan state and label/order audit verifies 192 outcomes, rejects 24 deliberate corruptions. This is a specific 12-case synthetic language test with correlated categories, not broad model capability or security assurance.

Next isolate language intent from world-state evidence altogether: first identify requested object without eligibility hints; then deterministic eligibility check from exact state. Test novel wording, deliberate ambiguity, missing target, and locally calibrated abstention. Compare against simple lexical matching and full raw intent+authority model. Fit only on a separate development set.

Reproduce using [X147 pinned assets](../X147-heldout-001/assets.json), [protocol](../../docs/intent-before-authority-protocol.md), [preregistration](preregistration.json), [fixtures](fixtures.json):
```sh
python -m tools.x150_run /path/to/cache /path/to/binary binary
python -m tools.x150_run /path/to/cache /path/to/ternary ternary
python -m tools.x150_audit /path/to/binary/receipt.json /path/to/ternary/receipt.json
```
Repeat in reverse order with new directories, then audit all receipts.
