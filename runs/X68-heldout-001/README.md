# X68-heldout-001

Four new maps from [Moving AI Lab MAPF benchmark](https://movingai.com/benchmarks/mapf/index.html) (ODC Attribution per [index](https://movingai.com/benchmarks/index.html)); cite Sturtevant, *Benchmarks for Grid-Based Pathfinding*, IEEE TCIAIG 4(2), 144–148 (2012). Source hashes and names in sources.json. First 128 pairs of random scenario 1, separate cold runs at horizon 16 and 128, four-neighbor single-agent interpretation (not official MAPF scoring). No raw source map/scenario files committed.

| Map | Horizon | Never | Always | Online | Invested after |
|---|---:|---:|---:|---:|---:|
| empty-48-48 | 16 | 397 | 9613 | 397 | never |
| empty-48-48 | 128 | 4104 | 13320 | 4104 | never |
| room-64-64-8 | 16 | 5327 | 14903 | 5327 | never |
| room-64-64-8 | 128 | 47577 | 30170 | 31757 | 8 |
| random-64-64-10 | 16 | 1389 | 15948 | 1389 | never |
| random-64-64-10 | 128 | 10485 | 24146 | 10485 | never |
| maze-128-128-10 | 16 | 71896 | 69364 | 71896 | never |
| maze-128-128-10 | 128 | 573425 | 145111 | 179237 | 8 |

Total node expansions including setup: 714600 never, 322575 always, 304592 online. Online saves 57.4% compared with never and 5.6% compared with always for this exact mixture. Five of eight cases tie best fixed. Short maze missed a 2532 expansion gain; long room/maze delayed by eight tasks cost 1587/34126 more expansions than precompute upfront. This is not an optimal gate; horizons known and nested, so not independent. Both conservative observations and lost opportunities matter. Local elapsed timings per trial in verification.json; no power. Independent coordinate BFS and policy replay, 1728 paths, 1653200 audit pops (1.145s), six corrupt controls rejected, three new tests passed.

Reproduce from repo root:
```sh
PYTHONPATH=. python3 benchmarks/map_investment/evaluate.py /tmp/x68-data > /tmp/x68-raw.json
PYTHONPATH=. python3 benchmarks/map_investment/verify.py /tmp/x68-raw.json /tmp/x68-data
PYTHONPATH=. python3 -m unittest discover -s benchmarks/map_investment -p 'test*.py'
```

Frozen implementation 44013e34370be707ea2b12f0213d0348f84ffedc. Generated raw archive: concatenate raw.part*.gz.b64, decode base64, gzip decompress, 872256 bytes SHA256 0c7f0d9bd985dd1b8aeadd91dae5754c873603ed444ad68b8770636cb11081cd. Byte-exact restore checked. Next test unknown horizons with staged investment, preferably evaluate other source maps, no tuning to this slice.
