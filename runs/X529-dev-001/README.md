# X529: compositional source-only regular-language proposals

[Protocol](../../docs/regex-compositional-proposal-protocol.md) published at `da79303eca080ec598d6371b70c855f93a3ba05d` before the run. Same pinned [X527 source](../../docs/regex-language-admission-protocol.md) and [X528 semantic partition](../X528-dev-001/README.md), verified digest. Select 120 of 394 heldout language classes by frozen digest order, one row per class, both text variants. 3,985 dev pairs. The generator takes dev text/target tuples and heldout row/variant/text tuples, never heldout programs. Before scoring, write a local-only candidate receipt; reverse train/query traversal produces exactly the same receipt. No raw dataset content republished. Reproduction command in run ledger.

All six preregistered gates passed. Rank up to five exact distinct candidate strings using raw lexical token/bigram Jaccard or template skeletons with explicit slot alignment. The typed arm uses class, literal and repetition-count slots learned from pairs; it changes actual program semantics by binding new values, rather than copying familiar full programs.

| Variant and proposal method | Top 1 exact language | Top 5 exact language | No candidate | Invalid candidates |
|---|---:|---:|---:|---:|
| Human, raw lexical | 0/120 | 0/120 | 0 | 0 |
| Human, literal/count transfer | 11/120 | 21/120 | 23 | 0 |
| Human, typed transfer | 41/120 | 68/120 | 3 | 2 |
| Generated, raw lexical | 0/120 | 0/120 | 0 | 0 |
| Generated, literal/count transfer | 40/120 | 48/120 | 22 | 0 |
| Generated, typed transfer | 86/120 | 102/120 | 1 | 6 |

Human top-five coverage rises from 17.5% to 56.7%, generated from 40.0% to 85.0%. Raw is zero **by construction** because all development languages are excluded from the heldout classes; it is not a competitive generative model. Typed transfer qualifies as a proposal mechanism, not an autonomous answerer: even the best top1 misses 79 human descriptions and 34 generated descriptions. A correct candidate in the list is not a selector's success. More importantly, the source-generated regex may not actually express its human paraphrase, and shared source generator motifs can still drive transfer.

Prepared 7,970 raw, 5,441 literal/count and 7,680 typed training records. 3,325 proposals, eight uncompiled/cap/grammar-invalid; all 3,317 valid candidates checked with original DFA product, zero disagreement with canonical signatures; 2,888 short distinguishing witnesses independently checked against Python fullmatch, no disagreement. Six deliberate controls passed. Exact reversed receipt digest `b9d2bcd6b333e6f13bb17eee0ea44e87ee27dc2d5809cde4c75ac68aa525d2e2`; selected class digest `5421c17e2b1b6b29f9ea5ce6798995787c7d73fa43183c7f4c985669fcd0e3af`.

| Cost component | CPU seconds |
|---|---:|
| Pinned partition reconstruction | 67.09 |
| Raw query ranking first / reverse | 19.55 / 15.93 |
| Literal/count query ranking first / reverse | 3.78 / 2.94 |
| Typed query ranking first / reverse | 1.05 / 0.90 |
| Shared independent evaluation | 41.04 |
| Full process CPU / wall | 154.65 / 154.84 |

Typed query ranking is cheaper in this implementation because shape buckets prune comparisons; this is not a full-system speedup ratio, and verification, initialization, repeated attempts, and partition construction count. No model checkpoint loaded, no inference, no live user intent, no power measured. Disposable workspace does not contain Dory/Inkling models/runtimes; their previously documented prerequisite remains, so this is the cheap control for actual model comparisons. [Raw result](result.json).

Next use the 274 untouched semantic classes rather than optimizing these heldout labels. Test whether independent counterexample questions recover true reference programs from a proposal family while rejecting out-of-family candidates, with a strong direct-selector baseline and separately timed ordinary DFA versus recurrent weight execution if justified. The reference program is an offline oracle, not authorization for real-world work.

## Verification

Three focused tests passed. Repository validation and final full suite recorded below.

Full pinned-dependency suite: 586 tests, 585 passed, one skipped. Corpus (4,537 records), resources (61 pinned entries), preregistration, findings/frontier/site, links and diff checks pass.
