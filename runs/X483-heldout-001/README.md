# X483: typed conditional version-space queries

**6/6 gates, bounded synthetic success.** Explicit alternative conditional hypotheses avoid unsupported unanimous output on these fixtures. At two labels distinct query behavior beats raw-count active querying modestly; four labels provide much more coverage. Do not promote a production skill solely on this evidence.

[Protocol](../../docs/wsp-conditional-query-protocol.md). 63 tasks, 1,512 separate test rows; 3 demonstrations and 12 available query labels per task. Declared finite categorical domains, typed fields, exhaustive 848 candidates (8 flat plus 15 predicates × 56 distinct ordered atom pairs), not a general-purpose synthesis language. No model or neural forward; reference evaluator is scored independently. Candidate vectors may be evaluated on unlabeled test inputs for scoring, but queries depend only on remaining pool. Equal-case predicate is categorical inequality, expressible by reversing branches of equality.

## Results

Each cell is correct / wrong / held across 1,512 cases, unless noted.
| Policy | Top | Consensus | Guarded | Candidate ceiling | Queries |
|---|---:|---:|---:|---:|---:|
| initial | 1098/414/0 | 21/0/1491 | 21/0/1491 | 1458 | 0 |
| flat | 721/167/624 | 721/167/624 | 319/28/1165 | 721 | 126 |
| hash | 1124/388/0 | 367/0/1145 | 244/0/1268 | 1458 | 126 |
| raw | 1116/396/0 | 433/0/1079 | 346/0/1166 | 1458 | 126 |
| distinct | 1088/424/0 | 465/0/1047 | 375/0/1137 | 1458 | 126 |
| distinct4 | 1363/149/0 | 1191/0/321 | 904/0/608 | 1458 | 252 |
| full | 1403/109/0 | 1287/0/225 | 1078/0/434 | 1458 | 756 |

Consensus by target rule (216 rows each):
| Target rule | Flat | Distinct2 | Distinct4 | Full |
|---|---:|---:|---:|---:|
| plain | 216/0/0 | 62/0/154 | 132/0/84 | 146/0/70 |
| category | 61/11/144 | 64/0/152 | 198/0/18 | 205/0/11 |
| number | 35/13/168 | 73/0/143 | 205/0/11 | 212/0/4 |
| delimiter | 54/18/144 | 83/0/133 | 190/0/26 | 216/0/0 |
| equal | 21/27/168 | 59/0/157 | 202/0/14 | 216/0/0 |
| novel | 172/44/0 | 62/0/154 | 132/0/84 | 146/0/70 |
| outside | 162/54/0 | 62/0/154 | 132/0/84 | 146/0/70 |

For the four observable conditional modes, distinct2 improves from flat 171 correct/69 wrong/624 held to 279/0/585, while raw-count obtains 265/0/599. Distinct4 reaches 795/864 correct, no wrong, using 144 labels in these 36 tasks. Full reaches 849/864 for 432 labels. Across all tasks, distinct2 has 465 correct vs raw 433 and hash 367; all have zero wrong consensus, conditional on this declared family. Distinct4 guarded 904/0/608, 59.8% coverage at 100% observed precision. Guard is conservative: full consensus has 1,287 exact releases, but literal guard reduces to 1,078. Flat still wins on plain control coverage (216/216 vs full 146/216).

All conditional consensus arms hold all 162 gold-category twin rows (54 per plain/novel/outside mode); flat holds none and produces 98 wrong among novel/outside gold rows. The three siblings are indistinguishable over every allowed label. Full training exposes no gold evidence. The OOD reverse target has no candidate on those 54 rows; it is not discovered, only held by competing in-family alternatives. Do not infer robust unknown-family detection from this deliberately constructed case. In a different OOD case all candidates could agree incorrectly. Top choice is unsafe: even full outputs 109 wrong.

## Gates

- sample: PASS
- observable: PASS
- dedup: PASS
- precision_coverage: PASS
- independent_replay: PASS
- cost: PASS

## Reproduce

Freeze: 45a3cb320bb4d0748a68385d07267f773fc48a0b.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python3 tools/x483_conditional.py /tmp/x483-primary.json > /tmp/x483-primary-score.json)
(ulimit -t 240; python3 tools/x483_conditional.py /tmp/x483-repeat.json > /tmp/x483-repeat-score.json)
(ulimit -t 240; python3 tools/audit_x483_conditional.py /tmp/x483-primary.json > /tmp/x483-audit-score.json)
cmp /tmp/x483-primary.json /tmp/x483-repeat.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

Primary 1.688 CPU s / 17,664 KiB peak RSS, repeat 1.713 / 17,664, independent audit 0.824 / 15,996. Audit reconstructs exhaustive hypothesis vectors independently, all 63 tasks and 10,584 row-policy decisions (31,752 output slots), and rejects 252 altered receipts. Exact receipt SHA-256 c5b2dcfa9f2a787ab743425e759b0363a759c675a8028a50c8d5702c93181fd9. Independent replay shares generator and bounded grammar; no external transfer or learning claim. No energy estimates.

## Next

Use a fresh schema-bound text transform cohort with genuinely different predicate semantics, include out-of-family rules triggered within observed category values, and test whether unknown-family mistakes persist even with four queries. Only compile and version the conditional skill that passes an explicit semantic contract and independent output check. For W1/W2, preserve the hypothesis set, chosen clarifying example, source revision, receipt and abstention as separate typed objects; use a model only to propose predicates outside the bounded grammar. Compare against exact code before executing any recurrent coefficient bank. 
