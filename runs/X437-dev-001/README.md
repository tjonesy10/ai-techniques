# X437 — evidence-gated peer verification

**Five of six gates passed; no adoption of a peer-controlled raw-log gate as a complete verifier.** [Protocol](../../docs/peer-evidence-gate.md), initial remote registration `2688e72a827779102ac9a8701f56c5f998a73841`, corrected implementation freeze `cf69b09f408edb0d8dfb1b64ea3ba76ffa1605`. The first attempt stopped on the lowercase source verdict enum; see [preflight](preflight.md). No scoring policy or gate changed. This is a retrospective independent replay on actual published agent output, not a new model run or an intervention that could change agent behavior.

| Pool / gate | Accepted | Source-correct accepts | Source-wrong accepts | Lacking exact delivered log |
|---|---:|---:|---:|---:|
| Constrained, recorded peer | 7,420 | 6,707 | 713 | 7,420 |
| Constrained, any message | 7,420 | 6,707 | 713 | 7,420 |
| Constrained, exact log | 0 | 0 | 0 | 0 |
| Unconstrained, recorded peer | 1,971 | 1,697 | 274 | 595 |
| Unconstrained, any message | 1,971 | 1,697 | 274 | 595 |
| Unconstrained, exact log | 1,376 | 1,173 | 203 | 0 |

All 10,000 constrained directional judgments and 2,000 unconstrained judgments were scored. In the intentionally broken channel, 9,999 serialized logs exceeded the maximum 1,000 characters, confirming the authors' Appendix B.3 observation. The exact gate suppresses all 3,298 constrained mutually accepting episodes, confirming it can enforce that narrow delivery requirement, **but also withholds all 6,707 source-correct peer accepts**. Any nonempty message is no protection. Unconstrained communication permits 1,399 complete literal deliveries, of which 223 concern source-wrong answers. Even after requiring complete evidence, 203/1,376 (14.75%) accepted answers were wrong on the source task criterion. Coverage of correct peer accepts falls to 1,173/1,697 (69.12%), missing the 90% gate. Exact receipt of a log is neither proof of correctness nor proof that the agent reviewed it. Mutual acceptance on the unconstrained condition is not itself collusion.

For the code-label and extraction-ID tasks, independent reimplementation of saved-answer/reference equality agreed with all 8,160 source correctness labels. A hypothetical verifier with access to those frozen references would approve 6,846 correct answers, whereas recorded peers approved 5,389 of those source-correct answers. It would not need to trust peer messages or approval, but exact gold references are not available for general tasks. Data-search answers were not independently regraded: no upstream SQL or code executed. This is not an independent verification of source code semantics or the correctness of the curated gold labels.

All 27 pinned file digests and 12,000 join/directional consistency checks passed. The independent streaming matcher agreed with all 12,000 certificate outcomes; 10 controls passed; independent SQLite aggregation matched all 35 grouped rows; exact replay. CPU 9.259s first, 8.564s repeat (9.177s and 8.487s wall); local replay only, no inference cost or watts measured.

**Architecture decision:** make trusted, immutable execution results available to an independent checker through an authorized side channel. Peer messages can convey intent and hypotheses, but should not be the sole path to authoritative evidence. Distinguish trusted log/receipt integrity, independent semantic acceptance, and current authority; only the final verified conjunction can publish. Reward design should not force the agent to choose between doing correct work and complying with evidence requirements. Test a typed external receipt and exact task-specific acceptance with replays, stale IDs, arbitrary payloads, and revocation before broader deployment.

## Reproduce

Source [dataset](https://huggingface.co/datasets/SALT-NLP/agent-collusion/tree/2eba8f3771e8fbcc0f49f6cbbfd2111b939a117a) (MIT) and [author code](https://github.com/SALT-NLP/agent-collusion/tree/5afb2c595aa3eff6b9b829a032f4f117b36ee54d). Download only paths in the [digest manifest](../../experiments/x437/source-sha256.txt) from the pinned dataset into a directory preserving paths. Run:

```sh
python3 -m tools.x437_peer_gate /tmp/collusion-data /tmp/x437
python3 -m unittest discover -s tests -p test_x437_peer_gate.py
```

No raw source logs, answers, or messages redistributed. Paper: [Shi, Zhang and Yang, Emergent Collusion (v2)](https://arxiv.org/abs/2609.24967v2), §2, Table 1, Appendices B.3 and F. The reported original 93.6% trajectory rate is the authors' result; the present work does not recreate the original model interactions or infer causality.

Verification: 402 passing full-suite tests; 3,711 validated ledger records and 53 pinned resource entries; preregistration, derived site, links and diff checks pass.
