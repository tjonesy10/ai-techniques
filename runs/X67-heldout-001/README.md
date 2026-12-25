# X67-heldout-001

Two fixed public MAPF map/scenario slices from [Moving AI Lab](https://movingai.com/benchmarks/mapf/index.html), under ODC Attribution per [benchmark index](https://movingai.com/benchmarks/index.html). Citation: Nathan Sturtevant, *Benchmarks for Grid-Based Pathfinding*, IEEE TCIAIG 4(2), 144–148 (2012). These are single-agent four-neighbor unit-cost queries, not official MAPF scoring or official octile target distances. No raw source map/scenario files committed. Source hashes and URLs in verification.json.

| Map | Manhattan total expansions | Landmark total incl. setup | First break-even | Setup + search seconds (plain / memory) |
|---|---:|---:|---:|---:|
| maze-128-128-1 | 410588 | 111480 | 15 | 0.655 / 0.225 |
| random-64-64-20 | 13636 | 23375 | None by 128 | 0.030 / 0.046 |

All 512 paths independently checked for shortest four-neighbor length and legality. Reference BFS also independently reconstructs landmark choice and setup counts, auditing 794133 node pops in 0.548 seconds. Counts include the goal pop. Memory payload is four signed integer arrays (256 KiB maze, 64 KiB random), not full Python process RAM. See prefix counts in verification.json; precompute loses on both maps at one query, still loses on maze at eight. Single timings, no energy measurement. Six corrupt controls rejected, two unit tests passed.

Reproduce from repository root:
```sh
PYTHONPATH=. python3 benchmarks/map_memory/evaluate.py /tmp/x67-data > /tmp/x67-raw.json
PYTHONPATH=. python3 benchmarks/map_memory/verify.py /tmp/x67-raw.json /tmp/x67-data
PYTHONPATH=. python3 -m unittest discover -s benchmarks/map_memory -p 'test*.py'
```

Frozen code 7e9ee2e6f216f6436460ff5815d33d9ada9cb674. Archived generated paths and metrics: concatenate raw.part*.gz.b64, base64 decode, gzip decompress, SHA256 7d5512bde37d26e1675da73dc47a164e0798fa1efce164b7b024dec0f73911c6 (634356 bytes). Archive byte-exact restoration checked. No claims about general intelligence, novel search heuristic, or concurrency. Next assess a planner that earns its own preprocessing budget using only prior task and map observations, then freezes its choice on other source maps.
