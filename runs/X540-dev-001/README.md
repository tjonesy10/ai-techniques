# X540: shared-document observations and calculations

[Preregistered protocol](../../docs/document-dialogue-observations.md) | [Machine result](result.json) | [Driver](../../tools/x540_document_dialogue.py)

All six gates passed. Grouped all 1,490 turn rows into 421 dialogues, with no invalid turn index. Selected 24 different documents in hash order, admitted 98 qualified turns (47 direct observations, 51 calculations); five unqualified turns within selected documents remained held. Before selection cap, 20 groups lacked both qualified kinds, 27 duplicated a selected source, 350 remaining groups were skipped by cap. This is a retrospective source-assisted sample, not an estimate of corpus-wide task coverage.

| Checks per replay | Result |
|---|---:|
| Direct observations across both source versions | 94 exact |
| Calculations across both source versions | 102 exact |
| Changed dependent outputs / unchanged independent outputs | 62 / 36 |
| Old receipts invalidated after source edit | 98 |
| Three rehashed receipt mutations per accepted receipt | 588 held |
| Unqualified turns / rehashed sibling forgeries | 10 / 10 held |
| Scoped revocations | 24 held |
| Other current sibling receipts after revocation | 74 exact |
| Real child exits before and after commit | 48 recovered |

Reference arithmetic independently recomputed with Decimal at the typed locations. Version two alters a single source numeral without changing any coordinate; 62 dependent results changed, all 36 unaffected results preserved, but every old receipt became noncurrent. The runtime supports direct quantity observation via a distinct unary operation, not multiplication by one or a separate unchecked store. It rejects standalone constants, nonexisting references, extra operands and observation inside a longer DAG.

Reverse output digest matched `c16f104e96d4969f8140074de18a1da58bd28d49022f074d811f30283da88f2d`; wall 2.19/2.40 s. No modeling, cost benefit, production authorization or semantic source correctness claim. Revision and crash interventions are controlled synthetic mutations of public original documents. The trusted local SQLite source importer and fixture issuer remain part of the boundary. There is no evidence that the runtime can autonomously identify the correct source addresses.

Next: measure cost of repeated full document verification on the shared workload versus a trusted immutable manifest, preserving current revision, signed intent and exact replay. Separately qualify new semantic source address labels, with explicit negative controls for equal-valued wrong meanings.

Reproduce with the [pinned archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), SHA256 `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:

```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 420 python3 -m tools.x540_document_dialogue /tmp/convfinqa.zip /tmp/x540-result.json
python3 -m unittest tests.test_x540_observation -v
```

Publication: 615 tests (614 passed, one skipped), two new targeted regressions; X539 original count/digest and six gates reproduced after extending the runtime. 4,613 corpus records, 61 resources; preregistration, derived artifact, Markdown link and whitespace checks passed. Preregistration published before execution in commit `94084380483d6a2717e4fa7c0eb8ebc28e7c0ee6`.
