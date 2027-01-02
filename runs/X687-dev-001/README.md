# X687: direct-proof routing with one and two Dory loops

**Both depth arms fail the qualification gate.** 48 real CPU forwards, 24 per depth, on 12 frozen X685 qualification records only. [Protocol and implementation](https://github.com/tjonesy10/ai-techniques/commit/83c69cae87a9be6318afc163ed4e1eda872909cd); [frozen predictions](https://github.com/tjonesy10/ai-techniques/commit/c66c674ca1d4389046b8d65d39bac3f9ac64feac) committed before grading. The candidate process receives supplied relevant facts and answer-conditioned hypothesis, never reference proof or intermediates. This tests classification/routing of a fixed direct candidate, not free proof generation.

| Arm | Exact reference | Unmatched candidate | Hold |
|---|---:|---:|---:|
| Always emit all facts in one step | 6 | 6 | 0 |
| Unique exact literal leaf | 0 | 0 | 12 |
| Dory one loop, paired orders | 0 | 0 | 12 |
| Dory two loops, paired orders | 1 | 0 | 11 |

The one-loop model chose option B in all 24 views, so order reversal forced all 12 holds. Two loops chose A eight times and B sixteen; eight pairs agreed (six correct reference routes, two incorrectly chose decomposition), four disagreed. One exact direct candidate, no unmatched candidates, far below five-exact gate. The absence of unmatched candidates reflects low coverage, not proof of semantic correctness. An unmatched direct proof could still be valid under a different derivation. No 19 reserve outputs accessed; no promotion or operational release.

CPU per arm including model load and 24 forwards: 526.54 vs 677.30 seconds (+28.6%); wall 92.36 vs 116.83 seconds; cumulative peak child RSS 3,284,168 KiB. Model download/check took 130.20 s wall, runtime restore/build 152.26 s wall; those setup CPU costs not instrumented. Input projection, weight verification and compilation took 9.08 s wall, 6.01 parent CPU s. The one exact two-loop match cost 677.30 inference-process CPU seconds, excluding shared setup/verification. No energy claim.

Replay grade with original pinned dev blob and locally regenerated forward logs: `python -m tools.x687_entailment_gate grade ../entailmentbank/dev.jsonl ../x687-private runs/X687-dev-001/choices.json`. The grade replay was byte-identical; the actual inference receipt includes exact model, runtime, input, prompts, probe and output hashes. A reproducible rerun is `python -m tools.x687_entailment_gate execute ../entailmentbank/dev.jsonl ../model-work ../x687-private /tmp/x687-choices.json`; measured times will differ. 25 targeted tests and seven repository checks passed. The benchmark's supplied relevant context and fixed hypothesis limit inference interpretation. Next diagnostic: count/structure-only baselines and per-case routing error analysis on the already-scored 12 (retrospective, not fresh evidence); keep reserve closed and do not change prompt thresholds after qualification.
