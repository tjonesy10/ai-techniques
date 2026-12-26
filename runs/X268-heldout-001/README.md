# X268: exact partial occupancy memory from textual observations

**Gates passed on a new external source.** On the 200 locked PatchWorld Maze tasks, a simple symbolic cell-belief map correctly inferred 2,877 next-observation wall bits without guessing any of the other 6,603. Each map resets per trajectory. Using only current and past observations, all three arms also predicted all 2,570 next positions and terminal flags correctly.

| Locked test, 2,570 transitions | Copy current walls | Exact pose cache | Cell occupancy |
|---|---:|---:|---:|
| Position / terminal correct | 2,570 / 2,570 | 2,570 / 2,570 | 2,570 / 2,570 |
| Known nonterminal wall bits (of 9,480) | 9,480 | 0 | 2,877 |
| Correct known wall bits | 7,287 | 0 | 2,877 |
| Incorrect known bits | 2,193 | 0 | 0 |
| Known coverage | 100% | 0% | 30.35% |
| Correct among predicted bits | 76.87% | Undefined | 100% |
| Full exact wall sets (of 2,370) | 1,124 | 0 | 0 |
| Primary process CPU seconds | .04378 | .04655 | .04293 |
| Peak RSS KiB | 15,144 | 14,612 | 14,636 |
| Peak prediction cache entries | 0 | 20 poses | 60 cells |

All 200 test layouts were distinct from the observed 32 train layouts. Independent audit scanned preceding observations directly instead of using the candidate's cache: every 7,710 predicted position/terminal receipt and every predicted/unknown wall bit matched; 28,440 nonterminal bits across three arms. All pose facts preserved (the baseline emitted none), exact candidate repeat SHA-256 `fe74b6ca1308855da1f38b582eb2420422158cc9015c125f4438dafde07087bb`. Audit CPU .15910s, peak RSS 18,476 KiB. Candidate repeat .03279s. Python subsecond timings are noisy; do not claim robust speedup. The 60 entries count cell facts only; cell arm also maintains a pose cache for consistency checks, and all arms keep a pose ledger for those checks. Process RSS includes all state.

## Interpretation and limits

The source test consists of paths on which the next nonterminal pose never appeared previously in the same episode. Thus the pose cache's zero coverage is not evidence that pose caching fails in revisiting environments. A single-step geometric rule (the previously occupied position is open) may explain much of the additional coverage; the registered comparison does not isolate how much genuinely long history adds. Cell occupancy predicts no complete wall set: all its assertions are partial. Copying the previous observation gave 2,193 wrong bits, a useful demonstration that plausible-looking complete text can be less reliable than a partially specified world model. Cell memory's extra footprint is not a compression claim.

Train-only observation established the static-cell hypothesis (64 trajectories, 1,011 transitions; zero conflicts; 2,057 supported bits, zero wrong, 1,831 unknown before test freeze). Source-author trajectories are the independent reference, not ground truth over unobserved full layouts. Both parsers share text coordinate and direction conventions; no full map used. No live planning, model inference, arbitrary code execution, energy, or full PatchWorld reproduction. Next: compare cheap one-step reciprocal and bounded recent-cell caching versus all history, with a distinct fresh environment or a preregistered task/trajectory split involving revisits. Test conflict handling for dynamic maps.

## Reproduction

[Protocol](../../docs/patchworld-partial-observation-protocol.md); freeze `3e1b94946ba6a824a584d64c4d842f96d2239f8e`. Pinned source [PatchWorld trajectories](https://huggingface.co/datasets/HKBU-KnowComp/patchworld-trajectories/tree/a98456f1d6495246f2400933a827b56892183f02), author-declared MIT, maze test and manifest digests recorded in protocol.
```sh
python -m tools.x268_patchworld_maze copy test test.jsonl task_manifest.json copy.json
python -m tools.x268_patchworld_maze pose test test.jsonl task_manifest.json pose.json
python -m tools.x268_patchworld_maze cell test test.jsonl task_manifest.json cell.json
python -m tools.x268_patchworld_maze audit test test.jsonl task_manifest.json copy.json pose.json cell.json
python -m tools.x268_patchworld_maze cell test test.jsonl task_manifest.json repeat.json
cmp cell.json repeat.json
python -m unittest tests.test_x268_patchworld_maze
```
