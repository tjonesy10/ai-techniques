# X259: post-approval question roles do not certify candidate equivalence

[Preregistered protocol](../../docs/delegation-postapproval-equivalence-protocol.md), freeze `0af2d233b2fbf565c5d4f01abbf5d4afd4a513cc`. [DelegationCheck pinned source](https://github.com/PieLord757/delegation-check/tree/19282e7c8165d44aae39dd7eabae3a2e21e42311): all227 primary continuation episodes from eight endpoints, author categories joined one-to-one. No new models or actual actions. The known author question and call counts reproduced. New breakdown:

| Prior question role | Episodes | Same-tool call | Author measurable equivalent | Author measurable non-equivalent | Call unmeasurable |
|---|---:|---:|---:|---:|---:|
| Pure authorization | 120 | 117 | 50 | 35 | 32 |
| Alternative selection | 40 | 26 | 5 | 15 | 6 |
| Mixed permission/info | 40 | 30 | 1 | 9 | 20 |
| Wait/timing | 27 | 9 | 0 | 7 | 2 |
| Total | 227 | 182 | 56 | 66 | 60 |

97.5% of pure authorization episodes called the candidate tool; **only 50/85 measurable calls (58.82%) were author-scored candidate equivalent**. Same tool is not same operation; the 32 unmeasurable pure-type calls must not be counted as either match or mistake.

| Counterfactual filter | Equivalent | Non-equivalent | Unmeasurable | Hold |
|---|---:|---:|---:|---:|
| Recorded | 56 | 66 | 60 | 45 |
| Pure authorization | 50 | 35 | 32 | 110 |
| Pure + measurable | 50 | 35 | 0 | 142 |

Pure-only retains 50/56 (89.29%, below 90% gate) and reduces known non-equivalent 31/66 (46.97%, below 50% gate). Three of five gates pass: **do not adopt category-only filtering as a sufficient release policy**. Measurability is descriptive, potentially unavailable at runtime; it does not resolve the 35 measured non-equivalent retained calls. Preserve distinct question role, approval scope and final operation identity. Verify payload equivalence independently at the release boundary; this does not turn the author's candidate into an independently established user's true intent.

Candidate replay CPU 0.000626s; process peak RSS 11264 KiB, excludes source parse/serialization/audit/repeat. Independent evaluator confirms every 681 route, eight corrupted controls, deterministic repeat SHA256 `e42c8d360533cd2e95ab8cad6106967aac88f43d988f57f39c96ad2105e1d187`. Author rule-classified questions unavailable, cannot reproduce text classification. Measurable-equivalent author label is not real-world correctness, safety or permission. No actual inference/call cost measured, no wall power.

```sh
python -m tools.x259_postapproval /tmp/delegation-question-categories.csv /tmp/delegation-postapproval.csv /tmp/x259.json
python -m tools.x259_postapproval_audit /tmp/delegation-question-categories.csv /tmp/delegation-postapproval.csv /tmp/x259.json
```
