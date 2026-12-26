# X260: finite joint-state interpreter for short-horizon cooperative plans

[Preregistered protocol](../../docs/tandembench-short-protocol.md), freeze `a1c7a523f1ce841412864a2fa7087d1799495984`. [TandemBench](https://github.com/lililibaohang/TandemBench/tree/f4ce0b327a2708d4d2903dda6a8a8df5154288b0) English v1.0.0 CC BY4.0, [paper](https://arxiv.org/abs/2611.05827v1). All 800 short-horizon selection presentations (200 logical questions, four rotations), excluding 800 explicitly long-horizon and 3,200 optimality-verification presentations before scoring. No learned model. Parse explicit recipe/state/program/goal grammar and execute both agents' constrained movements, handoffs, timer and condition checks. Author answer keys never read by candidate. This is brittle controlled-template interpretation, not general natural-language understanding.

| Method | Correct /800 | Answered | Accuracy over all |
|---|---:|---:|---:|
| Fixed A | 200 | 800 | 25.00% |
| Shortest parsed total commands | 208 | 672 | 26.00% |
| Joint world-state interpreter | 580 | 588 | 72.50% |

**98.64% agreement among answered presentations** (580/588); eight answered incorrectly. Coverage 73.50%, overall 72.50%, below the preregistered 80% coverage and 75% accuracy gates. Improvement over best baseline +46.5 percentage points. 145/200 logical groups correct in all four rotations; 147 groups produced an invariant answer, all 200 groups invariant including abstention. Process goal presentations: 544/764 correct, 552 answered; holding goal 36/36 correct. Among 2,688 parsed option simulations: 1,928 reached, 760 static deadlock, no cap. Unparsed 128 presentations: counter-empty wait 116, appliance-empty wait12 (some presentations expose different first error under rotation). Other 84 abstentions have no unique finite answer in the frozen interpreter. Retain them all; no post-hoc grammar fixes in this result. The logical group, not four presentations, is the natural unit of uncertainty.

Candidate parse/simulation and receipt creation CPU 0.500s total (~0.63ms per presentation averaged across answered and abstained), peak process RSS 69376 KiB including all decoded inputs. Excludes input decoding, output serialization, independent audit and repeat; not a comparison to published models on the entire benchmark. Power not measured. Independent source-answer join, group rotations and unique finite ordering verified; separate closed-form navigation reproduced all 800 decision receipts; five altered receipts rejected; deterministic SHA256 `c71b851e400e447b1841c2ca1547b391d819471c7e4631d8edc0284f834206ec`. Shared physical transition engine, no independent physical timing checker. Marked partial verification, four of six gates passed.

Next: fix empty-location wait as an explicitly identified coverage gap in a new version, not in this frozen score; develop independently replayed step traces to diagnose residual non-unique and wrong cases. First verify exact short-horizon logic on held-out synthetic mutations, then score the expanded variant as development on this now-observed source. Long-horizon continuation and paired verification need new global search; do not compare this restricted split with full published leaderboards.

```sh
python -m tools.x260_tandem_short /tmp/tandem-decision-inputs.jsonl /tmp/x260.json
python -m tools.x260_tandem_short_audit /tmp/tandem-decision-inputs.jsonl /tmp/tandem-decision-answers.jsonl /tmp/x260.json
```
