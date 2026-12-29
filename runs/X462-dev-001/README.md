# X462: Source-bound uncertain observation synthesis

[Protocol](../../docs/wsp-uncertain-observation-protocol.md) · [Score](score.json) · [Independent audit](audit.json) · [Preregistration](preregistration.json).

Fresh 64 in-family teachers (24 <=3 states, 40 strict four states); four outside controls. Synthetic 15% unresolved source receipts and 20% flipped untrusted labels. A current-source hash is supplied by the fixture. This tests conservative evidence semantics, not natural-language understanding or learning model weights from real observations.

| In-bound arm | Correct whole program | Wrong program | Hold | Covered predictions / 8,128 | Wrong predictions | Reads | Input symbols |
|---|---:|---:|---:|---:|---:|---:|---:|
| Untrusted nearest guess | 4 | 60 | 0 | 8,128 | 2,018 | 2,048 | 10,305 |
| Passive source checks | 17 | 0 | 47 | 6,605 | 0 | 2,048 | 10,305 |
| Active source checks | 52 | 0 | 12 | 8,114 | 0 | 1,245 | 5,081 |
| Full source scan | 52 | 0 | 12 | 8,114 | 0 | 8,128 | 41,088 |

Active identifies every teacher identifiable with full available evidence, 52/64 vs 17/64 passive. Source reads -84.7% (symbols -87.6%) vs full, despite ~6.2x higher *local selection CPU* (0.923 vs 0.149 s, includes selection and filtering). Active covers 99.83% of bounded word predictions with zero wrong predictions. For 12 cases more information is necessary; no forced compilation. Across 52 identified active programs 416 longer float32 traces through lengths 8/12/16/24 match every teacher output prefix. Numerical exact execution does not prove correct induction outside the assumed family.

Outside the bound, active returns no whole-program singleton for the four controls, but 41/494 unanimous predictions are **wrong**. Passive returns one wrong singleton and 30 wrong partial predictions; full scan finds no surviving candidates for all four. Agreement among remaining hypotheses is not truth when the family is wrong. The full scan's 508 additional outside-source reads are recorded separately; it is not free. No open-world release is warranted. Future test must track model misspecification and source correction/revocation after a specialist has been released.

2,176 invalid source controls blocked (stale, scope swap, altered bytes, pinned malformed text); 272 histories independently reconstructed from all labeled machines and three corruptions rejected. Receipt byte-identical on repeat. Primary 3.019 CPU s (bank 0.624, compilation + numerical rollout 0.203), peak 72,960 KiB; independent audit 5.263 CPU s. All six frozen gates pass. No LLM, real semantic perception, power measurement or provider latency. The synthetic trust manifest is an assumption, not authority in real deployments.

Commands:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.x462_wsp_observation /tmp/x462
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. python3 -m tools.audit_x462_wsp_observation /tmp/x462
cmp /tmp/x462/receipts.json.gz runs/X462-dev-001/receipts.json.gz
python3 -m unittest discover -s tests -p test_wsp_observation.py
```
