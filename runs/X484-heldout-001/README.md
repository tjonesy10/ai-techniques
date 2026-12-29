# X484: joint support is not semantic coverage

**5/6 gates. No adoption.** A wider finite grammar recovers conditional interactions and correctly holds missing joint support, yet exact signature coverage still accepts every hidden suffix error in observed cells. The same observed labels are compatible with both correct and incorrect programs. More labels can increase confident errors when the mechanism is absent from the candidate language.

[Protocol](../../docs/wsp-joint-coverage-protocol.md). 63 synthetic sibling tasks, 2,268 separate test rows; 3 demonstrations and 16 possible query labels each. Randomized column order, independent strings and three seeds; 400 single-predicate candidates and 6,280 two-predicate candidates. No pretrained model, no neural execution, no external source claims. The exact rule is an ordinary-code reference supplied to the label provider, not known by the learner.

## Results

Each cell is correct / wrong / held across all 2,268 rows.

| Policy | Top | Consensus | Marginal | Pair support | Exact signature |
|---|---:|---:|---:|---:|---:|
| Single4 | 1638/306/324 | 1638/306/324 | 1638/306/324 | 730/68/1470 | 559/51/1658 |
| Single16 | 1386/234/648 | 1386/234/648 | 1386/234/648 | 1296/144/828 | 1296/144/828 |
| Pair-hash4 | 1862/406/0 | 858/56/1354 | 834/56/1378 | 724/56/1488 | 637/49/1582 |
| Pair4 | 1922/346/0 | 1627/137/504 | 1603/137/528 | 1399/137/732 | 702/54/1512 |
| Pair8 | 2034/234/0 | 1980/144/144 | 1980/144/144 | 1746/144/378 | 1075/83/1110 |
| Pair16 | 2034/234/0 | 1980/144/144 | 1980/144/144 | 1872/144/252 | 1872/144/252 |

All paired-family candidate ceilings are 2,070/2,268. The single-family ceiling falls from 1,638 to 1,386 as more labeled interactions expose contradiction. The eight-label pair policy matches the 16-label consensus on this cohort (504 vs 1,008 labels across all tasks), but not the observed support guards.

### Disaggregated failure analysis

| Target | Single16 consensus | Pair4 consensus | Pair8 consensus | Pair16 signature |
|---|---:|---:|---:|---:|
| Plain | 324/0/0 | 274/0/50 | 288/0/36 | 288/0/36 |
| Single threshold | 324/0/0 | 208/0/116 | 324/0/0 | 288/0/36 |
| Observable conjunction | 0/0/324 | 216/0/108 | 324/0/0 | 288/0/36 |
| Observable XOR | 0/0/324 | 244/0/80 | 324/0/0 | 288/0/36 |
| Missing conjunction | 288/36/0 | 274/0/50 | 288/0/36 | 288/0/36 |
| Reversal on missing conjunction | 288/36/0 | 274/0/50 | 288/0/36 | 288/0/36 |
| Hidden suffix reversal | 162/162/0 | 137/137/50 | 144/144/36 | 144/144/36 |

Pair4 consensus correctly releases 460/648 observable conjunction/XOR rows at four labels, vs passive 322/648; both zero wrong. At eight labels it reaches all 648. On 108 missing-cell twin rows (plain, missing, reverse), all paired consensus arms hold every row while both single consensus arms release 36 correct and 72 wrong. Pair support alone also blocks these single-family mistakes. This is an explicit finite ambiguity, not discovery of an unknown rule.

The same-signature failure is different. Every observed cell includes a heldout suffix-Q example with a target reversal outside the DSL. All 144 such examples have identical declared predicate signature to an observed example, all candidates surviving the full label pool agree incorrectly, and all three guard levels release the incorrect value. The exact-signature policy therefore achieves 92.86% release precision (1,872/2,016) at 88.89% coverage; missed the 95% gate. A larger candidate set is not authority. Even 100% support across *declared* predicates cannot reveal an omitted predicate. More evidence from the same cells merely increases release coverage. A source-defined contract covering the semantic boundary, an independently checked rule, and revision binding are required. No general safe skill promotion.

## Gates

- Sample and split: PASS
- Pair16 improves observable interactions vs single16, no additional wrong there: PASS
- Pair4 improves observable interactions vs hash4, no additional wrong there: PASS
- Missing-cell twin ambiguity: PASS
- Signature precision >=95%, coverage >=50% across all modes: FAIL
- Independent replay, mutation rejection, repeat and CPU cap: PASS

## Reproduce

Freeze: 5ff6b81ad96b5fba25b4cad01817121d90d71387.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python3 tools/x484_joint.py /tmp/x484-primary.json > /tmp/x484-primary-score.json)
(ulimit -t 240; python3 tools/x484_joint.py /tmp/x484-repeat.json > /tmp/x484-repeat-score.json)
(ulimit -t 240; python3 tools/audit_x484_joint.py /tmp/x484-primary.json > /tmp/x484-audit-score.json)
cmp /tmp/x484-primary.json /tmp/x484-repeat.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

Primary 2.161 CPU s / 23,936 KiB peak RSS; repeat 2.452 / 24,064; audit 2.898 / 27,988. Exact reference label computation alone 0.0167 / 0.0040 CPU s, excluding synthesis and independent replay. This is not an equivalent acquisition baseline: reference knows target rule. No user label time or power measured. Audit reconstructs all 13,608 row-policy decisions (68,040 predicted slots), all query sequences and candidate counts; 252 altered receipts rejected. Exact repeat digest `d28a9f415613503f9fc9b2af8c408d46f1bca81952cd0deef216203608180113`. Shared fixture generator; no external generalization. 51 WSP regression tests pass.

## Next

Freeze a source-authorized conditional skill contract before weight compilation, including scope, allowed predicate features and explicit invalidation across source revisions. Compile its conditional selector and text atoms into a shared recurrent bank with no host-computed branch selector. Independently verify both transitions and exact outputs on fresh mixed field orders and changed revisions, compare to ordinary code, and refuse candidate-only releases when the contract is incomplete. For W1/W2 keep the proposed skill, contract, verified artifact, deployment revision and observed output distinct. Do not retrofit suffix Q into X484 or report training on these rows as new transfer.
