# Retrospective error analysis of X670

This is a same-author diagnostic of **already scored** public training
rows, not a new test, independent review, trained guard, or generalization
estimate. No held-out test or validation rows were read. Verify the
pinned train file and original frozen manifest, recompute every alternate
choice, then inspect all 32 incorrect literal proposals. For valid
counterparts inspect the first three correctly answered but vetoed rows
in each veto arm (nine total, frozen manifest order). The category and
note are qualitative manual annotations; the counts and row identities
are machine-checked. No source text is included in the artifact.

| First issue (one per error) | Escaped veto | Caught |
| --- | ---: | ---: |
| Unrelated passage | 5 | 0 |
| Related but insufficient passage | 1 | 1 |
| Label/question issue | 1 | 0 |
| Contrast or condition | 5 | 2 |
| Relation or requested slot | 3 | 11 |
| Implicit/paraphrased target relation | 3 | 0 |
| Total | 18 | 14 |

The residual failures distinguish two different problems: six have
insufficient source evidence; eleven require deciding which relation,
entity, or condition the question actually asks about. One has an
apparent target/question defect (not adjudicated independently). Across
all 32 errors, the target appears under the X669 expanded match only
ten times. The current expanded matching and echo checks cannot establish
the requested semantic relation. The nine valid counterexamples also
include legitimate premise repetition, definitions with distracting
neighbors, and explicit contrasts. Vetoing all such surface patterns
would discard real evidence. The full 153 correct vetoes are counted,
not manually annotated.

## Next action

Stop adding lexical vetoes to this exposed sample. Admit an independently
authored evidence-bearing dataset, check provenance and overlap, freeze
a disjoint panel before scoring, and separate passage relevance,
typed question-to-relation binding, and acceptance of the resulting
answer. Treat answer strings as candidates, not proof. Require evidence
for the exact queried relation and qualifier; abstain on missing
premises, invalid reference, or unsupported semantic mapping. Use
gold relation annotations only in the evaluator; do not feed gold
combined facts or answer-derived hypotheses into the proposer.

Three discovery leads, not benchmark results:

- [QASC](https://arxiv.org/abs/1910.11473): two annotated facts behind
  questions; [publisher repo](https://github.com/allenai/qasc) notes
  that public test answers and facts are withheld. First candidate:
  source qualification on public labeled development/training only,
  reserving disjoint groups by both question and evidence, not merely ID.
  Facts are answer-conditioned, so this is an oracle-evidence subtask,
  not end-to-end retrieval.
- [EntailmentBank](https://aclanthology.org/2021.emnlp-main.585/):
  multi-step trees, with relevant-only, distractor, and corpus tasks.
  Useful for checking whether a candidate proof connects premise IDs
  and relations rather than only mentioning answer vocabulary.
- [WorldTree V2](https://aclanthology.org/2020.lrec-1.671/):
  structured multi-fact explanations for science questions. Useful as a
  longer-chain transfer after resolving the single-relation boundary.

These are source-discovery summaries; neither artifacts nor model scores
have been qualified here. The proposer must not access evaluation labels.
An executable reasoning proof still relies on the correctness of the
translation from natural-language premises, and a gold explanation does
not prove the cited evidence is independently true.

## Reproduce

```sh
python -m tools.audit_x670_failures TRAIN.parquet runs/X670-dev-001/manifest.json /tmp/x670-errors.json
cmp /tmp/x670-errors.json runs/X670-dev-001/diagnostics/error-analysis.json
python -m unittest tests.test_audit_x670_failures
```

The train download is pinned in the [original protocol](../../../docs/sciq-veto-train-diagnostic.md).
