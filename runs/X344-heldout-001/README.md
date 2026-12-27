# X344: Actual answerability readouts, not answer extraction

[Frozen protocol](../../docs/answerability-interface-protocol.md). Eight public SQuAD2 paragraphs each supply one answerable and one impossible question; both labels see identical paragraph text. Three prompts per question per model. Native and restricted choices share exactly the same actual next-token readout. A semantic YES/NO pool and the binary and four-letter option pools are distinct interface packages. UNKNOWN and CONTRADICTORY are epistemic holds, not the correct NO answer. An independently fitted lexical baseline scored 8/16 (2/8 answerable; 6/8 impossible; 2 false YES), threshold 0.8750, 0.007580 CPU s for fit and held, versus constant 8/16.

| Model | Readout | Interface | Correct /16 | YES correct /8 | NO correct /8 | False YES | False NO | Holds | Invalid | Case CPU s |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dory1 | native | letter2 | 4 | 1 | 3 | 2 | 3 | 0 | 7 | 187.48 |
| dory1 | native | semantic | 5 | 4 | 1 | 5 | 0 | 0 | 6 | 192.84 |
| dory1 | native | letter4 | 6 | 3 | 3 | 0 | 2 | 8 | 0 | 220.61 |
| dory1 | restricted | letter2 | 9 | 5 | 4 | 4 | 3 | 0 | 0 | 187.48 |
| dory1 | restricted | semantic | 10 | 7 | 3 | 5 | 1 | 0 | 0 | 192.84 |
| dory1 | restricted | letter4 | 6 | 3 | 3 | 0 | 2 | 8 | 0 | 220.61 |
| inkling3 | native | letter2 | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 908.57 |
| inkling3 | native | semantic | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 957.36 |
| inkling3 | native | letter4 | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 1019.39 |
| inkling3 | restricted | letter2 | 6 | 3 | 3 | 5 | 5 | 0 | 0 | 908.57 |
| inkling3 | restricted | semantic | 8 | 8 | 0 | 8 | 0 | 0 | 0 | 957.36 |
| inkling3 | restricted | letter4 | 3 | 1 | 2 | 0 | 4 | 9 | 0 | 1019.39 |

Frozen gates:

- dory1 semantic: 3/6; failed: correct_gain, false_yes, no_floor.
- dory1 extra: 1/6; failed: correct_retention, yes_floor, no_floor, cpu, cheap.
- inkling3 semantic: 4/6; failed: false_yes, no_floor.
- inkling3 extra: 2/6; failed: correct_retention, yes_floor, no_floor, cheap.

Full processes including setup, load and capacity preflight:

- dory1: 105.71 elapsed s; 603.84 CPU s; 3,274,400 KiB peak RSS.
- inkling3: 537.36 elapsed s; 2889.28 CPU s; 7,458,792 KiB peak RSS.

Both model-generated and candidate-restricted outputs are reported without post-hoc repair. Audited all 96 actual forwards, 192 choices and 256 max option logits; fixed source identity and prompt hashes; fitted lexical threshold uses 160 article-disjoint questions only; copied corrupted receipt rejected. The eight held source articles are public, prior model exposure unknown, ground truth is author annotation. Not answer extraction or proof of semantic correctness of an arbitrary source span. Fixed balanced prevalence and small matched panel; no claims about independent deployment, external authorization or energy.

[Report](report.json) · [Rows](rows.jsonl) · [Audit](audit.json)
