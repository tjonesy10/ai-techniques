# X572: GrainWiC source admission (no scored model)

[Registered protocol](../../docs/grainwic-source-admission.md) frozen
before acquiring the two files at commit
[e283702](https://github.com/tjonesy10/ai-techniques/commit/e28370202554793ca3e6651282b601fc0fd19567).
Publisher [dataset](https://huggingface.co/datasets/cardiffnlp/GrainWiC/tree/c0eae8a9555a11cba7c6c9fa6420ce21876cc7de)
and [paper](https://arxiv.org/abs/2609.20593v1); source terms CC BY-SA
4.0 and WordNet license, no raw redistribution. Acquired 1,624,620 bytes
total, Git blob pins and source SHA256 in receipts. No labels or gold
definitions accessed for grouping or selection. No learned inference
or evidence that the source is outside model pretraining.

| Scope | Eligible unique pairs | Normalized lemmas | Connected components | Diagnostic parity test | Test rows sharing train component |
|---|---:|---:|---:|---:|---:|
| Coarse | 2,796 | 20 | 20 | 1,402 | 1,402 |
| Fine | 1,185 | 923 | 922 | 581 | 141 |
| Both | 3,981 | 938 | 937 | 1,983 | 1,547 |

Raw 2,798 + 1,185 rows. Confirmed one invalid coarse target position
(zero-based row 1276) and one duplicate pair (row 518); neither
eligible. Fine lemma normalization gives 923 rather than the card's
924 raw words. Graph edges represent shared normalized lemma or
sentence, not necessarily shared answer evidence. Cross-config graph
is stricter than independent per-config splits. All row-level parity
test examples in coarse share components with parity train. This is
not a training set; do not fit using these examples. Fine supports
922 fine-containing cross-config components. Frozen hash selection
identifies 32 qualification and 32 subsequent assessment examples,
all from different components. Store only row indices, pair and
component hashes, no text or answers.

All six gates passed; independent pairwise graph/BFS reconstructs
3,981 member receipts and 64 selections, exact reverse-input repeat;
six malformed controls held on each replay. CPU 0.178/0.211 s,
wall 0.178/0.211 s, peak RSS 22,236/22,248 KiB, isolated audit CPU
2.054 s. These are metadata computations, not a matched classifier
benchmark. Source acquisition separately took part of the 9-second
end-to-end acquisition/run envelope. No wall-power or paid compute.

Next: lock a model competence protocol with explicit sense granularity,
paired prompt order and output controls, and an independent cheap
lexical comparator, on the frozen qualification cohort only. If
competence fails, do not inspect the assessment cohort labels or
edit weights for this task. Candidate senses from an independent
inventory may improve inference but never supply known gold definitions
as candidate inputs. A gold-definition check is privileged source
diagnostic only. Preserve different possible sense granularities rather
than declaring meaning is uniquely determined by a string.

## Reproduction

```sh
revision=c0eae8a9555a11cba7c6c9fa6420ce21876cc7de
for c in coarse_grained fine_grained; do
  mkdir -p "/tmp/grainwic572/$c"
  curl -fsSL "https://huggingface.co/datasets/cardiffnlp/GrainWiC/resolve/$revision/data/$c/test.jsonl" -o "/tmp/grainwic572/$c/test.jsonl"
done
python3 -m tools.x572_grainwic /tmp/grainwic572 /tmp/x572-forward.json
python3 -m tools.x572_grainwic /tmp/grainwic572 /tmp/x572-reverse.json --reverse
python3 -m tools.audit_x572 /tmp/grainwic572 /tmp/x572-forward.json /tmp/x572-reverse.json
python3 -m unittest discover -s tests -p test_x572_grainwic.py -v
```
