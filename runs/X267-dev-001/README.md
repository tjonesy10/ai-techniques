# X267: transfer the unchanged goal compiler to direct action comparison

**Development transfer passes every registered gate.** The X266 goal compiler, frozen without changes, eliminated all 84 abstentions in the X261 short-horizon direct action comparison task. This is reuse of the earlier DA dataset, not fresh held-out evaluation. The source-derived exact goal correction was learned on the VA development examples, not from DA answer letters. No weight training, new grammar rules or search.

| 800 previously scored direct-action presentations | X261 | X266 compiler + X261 simulator |
|---|---:|---:|
| Answered | 716 | 800 |
| Exact source-letter correct | 708 (88.5%) | 792 (99.0%) |
| All-four correct rotation groups | 177/200 | 198/200 |
| Rotation consistent incl. abstentions | 200/200 | 200/200 |
| Reached candidate plans | 2,376 | 2,688 |
| Deadlocked candidate plans | 824 | 512 |
| Primary process CPU seconds | 0.7863 | 0.6697 |
| Peak RSS KiB | 68,992 | 68,864 |

+84 exact correct decisions, all 708 previous correct retained, zero newly wrong. All 21 changed context groups (84 presentations) newly answered correctly. The eight previously wrong answers remain wrong and unchanged. All 716 unchanged presentations have identical receipts. Conditional correctness is 99.0% vs 98.88%. The original receipt reproduced X261 exactly. Both physical transition kernels and both versions of the alias matcher agreed on all 6,400 option timings and 1,600 decisions across the two arms, all 200 rotation groups, and five altered receipt controls were rejected. Candidate repeat was byte-identical; repeat CPU 0.9257s. CPU variability at this subsecond scale prevents a robust speed-up claim; even the repeat remained within the registered 1.20× primary baseline threshold. Independent audit CPU 3.647s, RSS 68,736 KiB.

The same exact compiler rule transfers between two reasoning contracts: independently verify direct plans or globally challenge a candidate set. Compounding a small symbolic correction is possible without weight updates or hand-editing the assistant's previous answers. It is not evidence of arbitrary language understanding, independent source-world generalization, or 20 W operation. Both tasks share the source grammar; the baseline and candidate use identical physics, and model state semantics remain conditional on the source interpretation. Eight DA source disagreements and 18 VA fresh caps remain unresolved. Do not optimize on this DA/VA corpus as new heldout; next test substantially different world models or a predeclared external language perturbation set.

[Protocol](../../docs/tandembench-da-goal-transfer-protocol.md), freeze `c0d796b1d8bd100e8ece00167e96003067822a5f`. Same pinned input/answer SHA-256 as X261.
```sh
python -m tools.x267_tandem_da_transfer baseline inputs.jsonl baseline.json
python -m tools.x267_tandem_da_transfer candidate inputs.jsonl candidate.json
python -m tools.x267_tandem_da_transfer audit inputs.jsonl answers.jsonl baseline.json candidate.json
python -m tools.x267_tandem_da_transfer candidate inputs.jsonl repeat.json
cmp candidate.json repeat.json
```
Candidate SHA-256 `dbde4bde18f3049a246eaaa1290156965df495e1a6e7a86aff754888ef652999`.
