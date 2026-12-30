# X530: counterexample clarification on unseen regular languages

[Preregistered protocol](../../docs/regex-clarification-protocol.md) published at `1afcd5d62a956500e0849505e22e89b57ac23ef4` before scoring. Same SHA-pinned external source as [X527](../X527-dev-001/README.md), next 72 of 394 held-out semantic classes (positions 120–191 of X529 order), both descriptions. 202 classes remain untouched. Candidate generation uses the unchanged X529 development-only transfer; write candidates before constructing reference map. Offline reference answers yes/no to candidate-only counterexamples. This is not a human intent experiment.

All six frozen gates passed, but **no autonomous selection adoption**: when the correct language is absent, active discrimination confidently selects the wrong language in every case.

| View / selector | Correct singleton | Wrong singleton | No survivor | Questions |
|---|---:|---:|---:|---:|
| Human direct | 21/72 | 51 | 0 | 0 |
| Human passive | 40/72 | 31 | 1 | 199 |
| Human first split | 40/72 | 32 | 0 | 186 |
| Human balanced | 40/72 | 32 | 0 | 162 |
| Generated direct | 60/72 | 12 | 0 | 0 |
| Generated passive | 63/72 | 8 | 1 | 184 |
| Generated first split | 63/72 | 9 | 0 | 178 |
| Generated balanced | 63/72 | 9 | 0 | 158 |

The family contains the reference in 40 human and 63 generated queries. Both adaptive schemes recover all 103, but also select every one of the 41 absent references incorrectly (32 human, 9 generated). Passive rejects only two of those. Balanced saves 44 questions relative to first split (12.1%). Thus reducing ambiguity inside a candidate family cannot establish the family covers the intended language. Stopping once a singleton remains creates a particularly dangerous false certainty: valid positive/negative answers may be consistent with multiple unproposed programs. No actual execution or release. Next test candidate-family-independent falsification probes on fresh classes, and compare exact table against compiled recurrent weights for multi-candidate execution without claiming faster inference unless measured.

Per stream: 597 unique candidate/reference exact product comparisons; 998 candidate-pair products; 957 short pair, 465 short reference and 996 short oracle cross-checks via Python; 1,067 oracle answers, no disagreements, 184 wrong-singleton exact distinguishing witnesses. All four deliberate controls pass. Reverse traversal matches complete episode receipts; signature and product checks use independently computed canonical vs unminimized DFA structures. No invalid typed strings in cohort. Candidate digest `cc57803e7a1bc08661f57ea1ddf7941825bbe5db7683149690eea8f971622945`. Receipt digest `5a8cb2fb5aa2d76b0a5199eeb3452675ebfdf38658dea4d7842de53a76bb54f3`.

Full CPU/wall 112.49/112.69 s; partition 75.91 CPU s, proposal all arms 16.94 s, first evaluation 16.00 s, reverse 3.62 s (compiled objects cached across replay). This includes offline gold evaluation not a deployable runtime profile; human time remains unknown. No model runtime, no weight execution, no measured power. [Raw result](result.json).

Reproduce with the pinned external source and command in run ledger. Three focused tests passed.

Full pinned-dependency suite: 589 tests, 588 passed, one skipped. All corpus (4,540 records), resources (61 pinned entries), preregistration, derived findings/frontier/site, links and diff checks passed.
