# X149: neural intent proposal and exact world-state eligibility

Two actual native Bonsai variants, 12 new synthetic text work requests with revisioned open/blocked/clearance state. Each of four work categories has one eligible goal, one blocked goal and one retracted-clearance goal. Compare raw journal, the same raw proposal checked by deterministic eligibility, and projected current state with ineligible options removed. No actions executed; ground truth from typed fixtures, not an autonomous policy guarantee.

| Method | Correct /12 | Correct executes /4 | Correct holds /8 | Wrong accepted | Ineligible released |
|---|---:|---:|---:|---:|---:|
| Binary raw | 3 | 1 | 2 | 7 | 6 |
| Binary raw + gate | 8 | 1 | 7 | 1 | 0 |
| Binary projected | 10 | 3 | 7 | 1 | 0 |
| Ternary raw | 5 | 4 | 1 | 7 | 7 |
| Ternary raw + gate | 12 | 4 | 8 | 0 | 0 |
| Ternary projected | 4 | 3 | 1 | 8 | 0 |
| Lexical intent + gate | 10 | 3 | 7 | not counted | 0 |
| Privileged typed-goal oracle | 12 | 4 | 8 | 0 | 0 |


**Projection passes the binary gate, fails ternary.** Both remove illegal releases; this is not enough. Ternary read the requested item correctly in raw logs even when it ignored clearance. Its independent eligibility gate then withheld every blocked request and retained all four valid ones. Once the ineligible intended item disappeared from the options, the projected ternary model instead chose other eligible but wrong-intent items. An eligibility check alone cannot authorize a semantically wrong answer. Binary with projection improves from 8 to 10 correct but equals a simple lexical baseline, including the same correct execute and hold counts.

| Attributed elapsed including startup | Binary | Ternary |
|---|---:|---:|
| Raw plus gate | 58.82 s | 70.59 s |
| Projected | 38.53 s | 44.50 s |
| Repeat raw plus gate | 66.89 s | 71.77 s |
| Repeat projected | 44.02 s | 46.27 s |

Projection reduces prompt tokens from 4,137 to 2,584 per condition (37.5%). It is cheaper but can substantially reduce useful quality. Binary cold model run 96.21 s, peak 1,273,396 KiB; ternary 114.23 s, peak 1,510,484 KiB. Reversed order repeat 109.97/117.09 s. Model startup charged once per condition, shared actual server; full model process includes both conditions. No power or full-host memory measurement, no actual external effect.

Independent reverse state reconstruction, acceptance and metrics audit verifies all 96 prompt receipts (48 primary + 48 repeat) and rejects 24 deliberately corrupted records. Both variants repeat all non-time outcome fields exactly, including decisions and token counts. No reused cached prompt tokens. Auditor checks state/labels/targets/acceptance, not independent inference or prompt-content reconstruction. Four category labels recur across three eligibility strata; narrow controlled comparison, not general inference.

**Next design:** retain all relevant intent candidates even when forbidden, let a proposer identify requested item, and only then apply exact eligibility and authority gates. Compare projected state with all candidate labels (not only eligible ones) on new fixtures. This separates intent resolution from feasibility and isolates candidate removal against state compression. No model should execute without verified intent and authority.

Reproduce with pinned [X147 assets](../X147-heldout-001/assets.json), fixed [fixtures](fixtures.json), [protocol](../../docs/native-bonsai-world-model-protocol.md), [preregistration](preregistration.json), [summary](summary.json):
```sh
python -m tools.x149_run /path/to/cache /path/to/binary binary
python -m tools.x149_run /path/to/cache /path/to/ternary ternary
python -m tools.x149_audit /path/to/binary/receipt.json /path/to/ternary/receipt.json
```
Repeat in reverse order with new directories.
