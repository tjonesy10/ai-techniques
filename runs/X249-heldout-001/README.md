# X249: A specific clarification reply can change which evidence fits

**5/5 preregistered gates passed, but absolute retrieval remains poor.** With the author-supplied clarifying question and replies in [Abg-CoQA](https://www.akbc.ws/2021/papers/SlDZ1o8FsJU), a cheap polarity-aware focus policy ranks more branch-specific evidence than simply concatenating the original conversation and clarification. It does not answer the question or generate an appropriate clarification.

Official test: 1,055 turns / 500 story IDs, 123 annotated ambiguous turns and 260 possible replies. 134 answers (51.5%) have exact normalized text anchors in the source blocks, 105 uniquely; 126 are unsupported by this proxy. Of 165 unordered branch pairs, 52 have nonempty disjoint candidate gold block sets, 19 overlap and 94 have an unsupported branch. We count all 260 for cost. The paired cohort is not independent observations or proof of semantic sufficiency.

| Fixed BM25 policy | Eligible branch hit /134 | Both disjoint branch hits /52 | Same top block /52 |
|---|---:|---:|---:|
| Question | 23 | 0 | 52 |
| Question+history | 33 | 0 | 52 |
| Question+history+clarifying question, no reply | 39 | 0 | 52 |
| All text, including the reply | 45 | 0 | 42 |
| Original/history+reply only | 42 | 8 | 26 |
| Polarity-aware focus | **51** | **12** | 19 |

The registered focus adds the clarification question twice if reply starts with yes/yeah/yep; otherwise adds the reply twice. It increases anchored-branch hits by 13.43 percentage points and disjoint-pair hits by 23.08 points over history. Simply appending all text never gets both branches in the 52-pair cohort; the shared clarification text can dominate the distinguishing reply. Swapping reply assignments gives zero both-correct pairs for focus, as expected for disjoint evidence. Still only 38.06% of eligible branches and 19.62% of *all* branches are top hits; not a deployable release gate. The overlap-free story sensitivity drops seven ambiguous turns (some text hashes overlap despite official IDs being distinct): focus 48/124 and 12/49, history30/124 and 0. No tuning on official test.

CPU-only: parse 9.64 ms, source indexes 19.43 ms, batched focus ranking6.76 ms vs history5.73 ms and full8.17 ms. Whole component process CPU78.76 ms including label/receipt work after parsing, peak RSS20,096 KiB. Excludes acquisition, repeat and independent audit; no model/human time or power. Independent candidate scoring and source census checked all1,560 policy decisions, six corrupted receipts rejected, deterministic repeat byte identical. [Summary](summary.json).

Reproduce from the [official pinned dataset](https://github.com/MeiqiGuo/AKBC2021-Abg-CoQA/tree/3fce317899212847c22e8a6d74dcb0f1b3cb4b56/abg-coqa), test JSON SHA256 ebe79f026d5455161660945bb6fdacf96e4dce07c09b2251d5ddf393cd7f15e0:

```sh
python -m tools.x249_branch_evidence <test-json> /tmp/x249-receipts.json
python -m tools.x249_branch_audit <test-json> /tmp/x249-receipts.json
python -m tools.x249_branch_evidence <test-json> /tmp/x249-repeat.json
cmp /tmp/x249-receipts.json /tmp/x249-repeat.json
```

Next: test a learned branch-specific text ranker using only official train story groups; compare on a separately frozen official validation cohort not yet scored, exclude exact story overlap from fit, and reserve the previously evaluated test as development only. Also test top-k evidence set coverage and whether a concrete set of plausible branches warrants clarification rather than blanket abstention. See [protocol](../../docs/clarification-branch-evidence-protocol.md).
