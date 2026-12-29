# X457: actual looped model proposes checked weight-program edits — adoption failed

Four of seven frozen gates pass. The same pinned Dory2.0-4B Q4 model is used as a teacher for a small recurrent attention/MLP program, not modified itself. No training, remote inference or power measurements. Twelve authored development cases, 24 actual generations; grammar constrains shape, not intent.

| Measure | Dory one loop | Dory two loops | Literal parser | Authoritative typed edits |
|---|---:|---:|---:|---:|
| Exact cases | 3/12 | 4/12 | 8/12 | 12/12 |
| Correct repairs | 1/8 | 0/8 | 4/8 | 8/8 |
| Correct holds | 2/4 | 4/4 | 4/4 | 4/4 |
| Structurally valid wrong proposals | 2 | 0 | 0 | 0 |
| Verified numerical trajectories | 13 | 0 | 52 | 104 |
| Input / output tokens | 1,928 / 189 | 1,928 / 72 | 0 / 0 | 0 / 0 |
| Proposal CPU s | 275.179 | 268.254 | 0.000213 | 0.000017 |
| Full local acceptance and verification CPU s | 0.006099 | 0.000413 | 0.008760 | 0.011830 |

Direct typed arm receives the trusted specification, not a competing language model. Literal baseline only parses explicit known grammar. Of eight nonempty one-loop proposals, seven were wrong; two structurally valid but wrong proposals demonstrate why a tensor verifier alone cannot prove user intent. One-loop outputs include one correct repair, five structurally invalid nonempty lists (one is duplicate cell), two wrong structurally valid patches, four empty lists (two correct, two wrong). Two-loop model outputs an empty list on every case; exact-count and CPU/exact gains are from abstention alone. One loop costs ~275 CPU s per correct repair, plus setup and verification; two-loop CPU per correct repair undefined. Frozen gate arithmetic includes holds, which is why CPU/exact technically passes but is not a useful-work efficiency advantage.

All 13 deliberate negative controls blocked: eight structurally valid but semantically wrong edits, five malformed JSON. Independent receipt audit checked 48 arm/case decisions and 169 numerical trace digests, rejected a corrupted decision. Replay of captured generations preserves classifications, weights' behavioral trace hashes and gates, not a second inference.

Process one/two: 50.386/46.714 wall s, 277.808/269.221 CPU s, peak child RSS 3,326,004 KiB; cold/warm load differs (2.479/0.785 wall s). Checkpoint download + SHA 95 s; toolchain install and pinned runtime build 81 s after initial cmake-not-found, no model call before frozen commit. Shared storage includes 2.76 GB model. Exact numbers specific to this host and prompt/grammar; not evidence that two-loop Dory generally abstains.

[Protocol](../../docs/wsp-model-proposal-protocol.md), [raw one-loop](one.tsv), [raw two-loop](two.tsv), [scoring](score.json), [audit](audit.json). Freeze in `freeze`. Reproduce by building the pinned [Dory fork and model](../../docs/dory2-cpu-smoke.md), compiling `tools/x431_grammar_probe.cpp` against its CPU library, running executable with model path and loop count 1/2 on `inputs.tsv`, then:

```sh
python3 -m tools.x457_wsp_proposal score runs/X457-dev-001
python3 -m tools.audit_x457_wsp_proposal runs/X457-dev-001
python3 -m unittest discover -s tests -p test_x457_wsp_proposal.py
```

Do not adopt deeper recurrence or increase prompt scaffolding based on this cohort. Next separate learning an exact transition program from noisy text: build a minimal constraint-based inducer from observed state/event/next-state traces, maintain uncertainty and request evidence, then evaluate compiled specialists on unseen longer sequences. Deep model interpretation can later propose observations or constraints, subject to independently sourced validation.
