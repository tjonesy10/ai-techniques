# X612 — ambiguous heuristic operators

[Published protocol and frozen implementation](https://github.com/tjonesy10/ai-techniques/commit/d96d18039d69899db3a96abf3549e793d7e9aaa8); [protocol](../../docs/heuristic-operator-protocol.md), [research synthesis](../../docs/heuristic-language-systems.md), [receipt](receipt.json).

All 48 nonce languages and 576 assessment commands per arm were evaluated. Both preregistered gates passed. Counts are exact-output releases (correct/wrong/held) across identity/reversal, irresolvable and out-of-class respectively.

| Arm | Identity/reversal (288) | Unresolved (144) | Rotation (144) |
|---|---:|---:|---:|
| Cawl 0 | 192/96/0 | 96/48/0 | 48/96/0 |
| Cawl random +1 | 184/80/24 | 96/48/0 | 20/40/84 |
| Cawl active +1 | 144/0/144 | 96/48/0 | 0/0/144 |
| Narrow bank 0 | 192/96/0 | 96/48/0 | 48/96/0 |
| Narrow bank random +1 | 184/80/24 | 96/48/0 | 20/40/84 |
| Narrow bank active +1 | 192/96/0 | 96/48/0 | 48/96/0 |
| Expanded bank 0 | 96/0/192 | 48/0/96 | 0/48/96 |
| Expanded bank random +1 | 152/0/136 | 48/0/96 | 0/20/124 |
| Expanded bank active +1 | 288/0/0 | 48/0/96 | 0/0/144 |

The expanded bank raised identifiable correct releases by 136 at equal extra-label budget, 152 to 288, and removed wrong out-of-bank releases (20 to zero). Its 48 releases within the unresolved family are double applications of identity/reversal, for which both possibilities agree; 96 other queries remain held. Mere consensus over an incomplete bank is **not** a safety guarantee, as shown by the passive and random rotation errors. Cawl did not learn reversal, which was outside its whole-span concatenation grammar; the expanded bank was explicitly given that primitive. Neither system discovered a new primitive. Active clarification cannot rescue a bank with the wrong inductive prior. The data are synthetic, constructed by the experiment author, and grade only operator outputs, not semantic intentions, text fluency, or source permissions.

CPU times are very short and coarse (several round to zero); no speed ranking is justified. No full-system RAM, power, external action or model comparisons measured. The source file was SHA-256 matched and only the reviewed stdlib grammar module was imported. The test used a separate list-based oracle, not an independent human annotation. The fixture, labels and assessment were produced by the same author, so this is developmental evidence.

Reproduce from the pinned Cawl source tree, without installing its package or external datasets:

```sh
git clone https://github.com/koriyoshi2041/cawl-inferior /tmp/cawl-x612
git -C /tmp/cawl-x612 checkout 47884e04edd91a44e0e36c7cc0f6351185a2eeed
timeout 60s bash -c 'ulimit -t 30; python3 tools/x612_heuristic_operators.py /tmp/cawl-x612/src/rulelab/rewrite.py'
```

Next: compare true primitive induction rather than supplied operator banks on independently defined small read-only inventory languages, with explicit unknown and contrastive held-out states. Regression: receipt partition counts, equal budgets and gate recalculation all passed; no changes to the frozen code or thresholds.
