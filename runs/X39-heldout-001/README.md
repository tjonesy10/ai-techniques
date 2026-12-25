# X39: Public STRIPS planning and checked suffix recovery

Registered 1393eb1ac70e51cb57527ce5d98e17acdfe2856d before acquiring the 32 selected problems. Primary PlanBench paper arXiv:2206.10498v4 reviewed through alphaXiv, pinned authors' repo fc638a1aff7df3fe7a1a1d289fa2c04cc24dc284; data-only retrieval, MIT repository. Source-manifest maps paths, Git blob identity and exact SHA-256; no third-party code executed. Independently implemented physical-stack simulator and exhaustive BFS verified all 32 optimal plans from each planner, 188 total unit actions each, optimum lengths 2–12.

| Exact search | Expanded states | Legal successor generations | Summed elapsed |
|---|---:|---:|---:|
| Uniform cost | 1,556 | 3,916 | 11.18 ms |
| A* delete-relaxed hmax | 567 | 1,563 | 228.18 ms |

A* expanded 63.6% fewer states but took ~20.4 times longer on tiny instances: cheaper breadth/uniform-cost search wins here. Heuristic complexity is not free; larger problems may have different break-even.

118 suffix/recovery cases: 59 no-change prefixes and 59 alternate legal single actions. Every unchanged suffix was valid and reached goal; every changed prefix produced a first invalid precondition in the stale suffix. Blind reuse fails all changed cases. Checked reuse then exact replan achieved 118/118 valid goals, as did always fresh A*. Forewent 668 of 1,445 fresh expansions (46.2%), and summed ~191ms vs ~396ms for fresh replanning. **All actual disturbances invalidated the suffix; all reuse savings came from unchanged state.** This does not establish safe useful reuse after unrelated changes or optimality of a reused suffix in alternate states. No suboptimal reuse observed because no altered state qualified. Next test meaningful two-action shifts that can preserve an unrelated goal/suffix, bridge-to-suffix repair versus full search, and/or larger generated plans with independent bounded verification.

All source plans and changed states verified by separate physical-support oracle; 64 deliberate self-stack and unmet-goal checks, one corrupted log control rejected. 67 unit tests. Local CPU, fixed order, durations only descriptive (tiny operations); no energy, real robot, model inference, general PDDL compatibility, goal authority or external execution. Public authored fixed subset, not a secret holdout and not direct replication of PlanBench's historical model evaluations.

Raw outcomes stored compact JSONL. To recreate verifier input:
```sh
python3 -c 'import json; from pathlib import Path; d=Path("runs/X39-heldout-001"); (d/"outcomes.json").write_text(json.dumps([json.loads(x) for x in (d/"outcomes.jsonl").read_text().splitlines()],indent=2)+"\n")'
python3 benchmarks/planbench/verify.py --data /tmp/x39-planbench --run runs/X39-heldout-001
```
Use source manifest to fetch exact pinned files; verify SHA-256 before evaluation.
