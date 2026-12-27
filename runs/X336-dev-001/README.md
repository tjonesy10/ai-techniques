# X336: Natural-language transfer of exact composition

[Frozen protocol](../../docs/boolq-composition-transfer-protocol.md). Eight balanced pairs of distinct official validation rows from [Google BoolQ](https://huggingface.co/datasets/google/boolq) (CC BY-SA 3.0), selected by fixed salted row index and text-length rules rather than model outputs. Each pair combines two independent natural passages, not multi-hop proof. Raw source text is not redistributed. All 48 real one-token forwards fit the frozen context bound.

| Backend | Readout | Facts | Direct pairs | Composed pairs | Direct errors despite both facts correct | False BOTH-YES | Case CPU s direct→composed | Tokens direct→composed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| dory1 | restricted | 13/16 | 1/8 | 5/8 | 4 | 3→0 | 143.08→184.70 | 2151→2623 |
| dory1 | native | 13/16 | 0/8 | 5/8 | 5 | 2→0 | 143.08→184.70 | 2151→2623 |
| inkling3 | restricted | 8/16 | 2/8 | 2/8 | 2 | 1→0 | 680.60→991.73 | 2306→2714 |
| inkling3 | native | 0/16 | 0/8 | 0/8 | 0 | 0→0 | 680.60→991.73 | 2306→2714 |

Restricted preregistered gates: dory1: 4/5 (fact_floor); inkling3: 2/5 (fact_floor, two_more_correct, beat_lexical).

Train-only lexical reference: 9/16 facts, 2/8 pairs; 4 wrong BOTH-YES; 9424 train rows (3 exact overlaps excluded); 24000 features, 192,008 coefficient bytes (not vocabulary or process RAM), 0.6961 training CPU s and 0.002301 case CPU s. sklearn 1.6.1. Constant YES_YES scores 2/8. Native and constrained classifications come from the same actual forward rather than independent evaluations. No authority to perform actions is implied by an answer.

Full processes including preflight and load:

- dory1: 58.52 elapsed s; 330.02 CPU s; 3,304,584 KiB peak RSS.
- inkling3: 309.82 elapsed s; 1675.92 CPU s; 7,512,840 KiB peak RSS.

Independent audit: 48 readouts, 96 choices and 16 lexical facts; deliberately modified valid choice rejected. These eight pairs are a tiny development cohort, not an official benchmark score. Pretraining overlap is unknown. Structured decomposition cannot repair wrong source readings; expansion should be tested on a fresh cohort rather than fitted to these eight pairs.

[Report](report.json) · [Audit](audit.json) · [Hashed rows](rows.jsonl)
