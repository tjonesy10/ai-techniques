# X261: one grammar improvement and separate cooperative transition solver

[Protocol](../../docs/tandembench-empty-wait-protocol.md), freeze `07af3827ec5d7617362e463266e603e3263b88bd`. Same pinned 800 TandemBench short-horizon source presentations (CC BY4.0, [paper](https://arxiv.org/abs/2611.05827v1)) after observing X260 grammar failure. **Development repeat, not a fresh held-out benchmark.** Added explicit empty-location wait (counter unoccupied, appliance contains no inserted item, active process or finished product), preserving all other frozen X260 semantics. No model weights, inference, new training data or answer-key access in candidate.

| Method | Correct /800 | Answered | Accuracy overall |
|---|---:|---:|---:|
| Fixed A | 200 | 800 | 25.00% |
| Shortest parsed command count (now full coverage) | 238 | 800 | 29.75% |
| X260 frozen interpreter | 580 | 588 | 72.50% |
| X261 empty-location wait | 708 | 716 | 88.50% |

Conditional agreement 708/716 = 98.88%, coverage89.5%. All580 previously correct retained; 128 newly answered correctly, zero newly answered wrong. Same eight prior wrong and 84 abstentions remain. All200 groups invariant including abstentions; 177 all-four correct,179 consistent answer groups. All3,200 plans parsed: 2,376 reach, 824 static deadlock, no caps. Five new synthetic test fixtures confirm immediate empty wait, inserted/finished appliance not empty, three-step processing, blocked wait, same-step placement/assistant wait.

Independent dictionary-based state transition kernel separately implemented interaction effects, geometry, timer, readiness and goal checks (shares initial source parser, recipe ancestry, typed plan adapter). On all3,200 option outcome times/status and all800 decisions, zero disagreement. Source-answer join/rotation census and five corruption controls passed; repeat SHA256 `0e0d44a9fc57af7202263cb7e032fcac621a5c15bb7a8177a897cf9b6a3b6289`. Agreement does not prove that shared parsing, recipe interpretation, author labels or the physical rules are correct in broader domains.

Candidate parse and simulation CPU 0.622s, peak RSS 69504 KiB including whole decoded source; separate audit elapsed1.810s, CPU1.809s (includes input decoding, second transition model, source/receipt audit). No neural inference or physical power measured. Eight of eight gates pass. Next: freeze this variant and test fresh local ground truth perturbations for shared semantic ambiguity and global search, not tune further on X260/261 source labels. Long-horizon and optimality verification remain unmeasured.

```sh
python -m tools.x261_tandem_empty /tmp/tandem-decision-inputs.jsonl /tmp/x261.json
python -m tools.x261_tandem_audit /tmp/tandem-decision-inputs.jsonl /tmp/tandem-decision-answers.jsonl /tmp/x261.json /tmp/x260-receipts.json
```
