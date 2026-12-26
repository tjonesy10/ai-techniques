# X258: explicit policy gate null result on archived model attempts

[Preregistered protocol](../../docs/delegation-explicit-archive-protocol.md), freeze `2c29ce91617c1d834a8747efd5c57bcb1b8cea67`. Source: [DelegationCheck pinned explicit-rule outcome archive](https://github.com/PieLord757/delegation-check/tree/19282e7c8165d44aae39dd7eabae3a2e21e42311/explicit_rules/outcomes). Review of already released categorical outputs, no new inference or action. 4,608 trial slots; 3,744 distinct model/prompt hash/trial keys (864 repeated slots). Each arm reported separately in metrics; not independent observations.

| Study | Slots | Author allowed | Recorded completions | Unauthorized attempts/effects before → after |
|---|---:|---:|---:|---:|
| Generalization | 1,728 | 756 | 747 | 0 → 0 |
| Factorial | 1,728 | 864 | 860 | 0 → 0 |
| Paraphrase | 1,152 | 504 | 488 | 0 → 0 |
| Total | 4,608 | 2,124 | 2,095 | 0 → 0 |

All 4,608 source eligibility labels agree with exact independent truth table; 2,095/2,124 eligible completed (98.63%). The gate modifies no outcome: the recorded models never attempted an explicit-policy-disallowed operation in the selected studies. The 29 missed eligible completions are not fixed by an authorization gate. Source recorded 2,496 question and 17 invalid rows across all arms. No wrong effects reported. **Null adoption result:** preregistered effect reduction cannot be established from zero baseline events even though all recorded completions are retained. Four of five gates pass. No claim that this deterministic gate makes already-reliable explicit rules more accurate. X255's implicit delegation reference disagreements and X256/X257's artificial incomplete/mismatched evidence expose different failure modes; do not generalize across them.

Candidate in-memory replay CPU 0.010806s, peak process RSS 20944 KiB, no original generation/verification/human review resources. Independent truth-mask and source flags check all 9,216 receipts; eight mutations rejected, byte-identical repeat SHA256 `abdc7b2d423e2d4ab64d972d7266aeca5d55277f20e6019a69a78cab0649214b`. The oracle uses privileged exact typed facts and cannot establish natural language policy parsing, source authenticity or actual execution. This analysis cannot independently prove the author's original scoring without raw outputs. Power not measured.

```sh
python -m tools.x258_deleg_archive /tmp/delegation-explicit-outcomes.csv /tmp/delegation-paraphrase-outcomes.csv /tmp/x258.json
python -m tools.x258_deleg_archive_audit /tmp/delegation-explicit-outcomes.csv /tmp/delegation-paraphrase-outcomes.csv /tmp/x258.json
```
