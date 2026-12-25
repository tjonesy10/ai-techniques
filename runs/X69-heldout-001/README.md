# X69-heldout-001

Four new maps, first 128 pairs of random scenario 1 from [Moving AI Lab MAPF benchmark](https://movingai.com/benchmarks/mapf/index.html), ODC Attribution per [index](https://movingai.com/benchmarks/index.html). Cite Nathan Sturtevant, *Benchmarks for Grid-Based Pathfinding*, IEEE TCIAIG 4(2), 144–148 (2012). Four-neighbor single-agent tasks, not official multi-agent MAPF scoring. Policy receives only arriving query, not endpoint sequence or horizon. Four nested prefixes are retrospective.

| Prefix | Never | One landmark | Four landmarks | Bulk online | Staged online |
|---:|---:|---:|---:|---:|---:|
| 8 | 40841 | 39441 | 75448 | 40841 | 49410 |
| 16 | 71793 | 55201 | 80966 | 71793 | 65575 |
| 64 | 356728 | 212722 | 137927 | 238931 | 184673 |
| 128 | 682017 | 382362 | 200369 | 302060 | 254972 |

All cost figures count actual setup and online node expansions. Staged saves 62.6% against never and 15.6% against online bulk at 128, but costs 27.2% more than always-four. At eight queries staged loses to always-one (25.3% more). Empty map correctly never bought; random staged bought unnecessarily before task 85; room/maze bought three tables and did not match best fixed four. The overhead proxy is not reliable marginal savings. See per-map prefixes, investments, elapsed and peak logical table bytes in verification.json.

2,560 paths and exact expansion counts verified via independent coordinate BFS and priority search, cache of reference counts indexed by query and landmark count, independent investment replay. Six corrupt controls rejected; three new unit tests passed. Audit 1,066,846 BFS + 1,302,105 A-star pops, 3.181s. Local timing only; no watts.

Reproduce:
```sh
PYTHONPATH=. python3 benchmarks/map_staging/evaluate.py /tmp/x69-data > /tmp/x69-raw.json
PYTHONPATH=. python3 benchmarks/map_staging/verify.py /tmp/x69-raw.json /tmp/x69-data
PYTHONPATH=. python3 -m unittest discover -s benchmarks/map_staging -p 'test*.py'
```

Frozen implementation 311c1d8eab4fa1232a40b1378b3cd16cb63a0c4c; input hashes in sources.json, no source data files committed. Archived outputs compact via lossless dictionary of 787 unique generated paths. Reconstruct using restore.py; byte-exact raw SHA256 e201a5e4c0907ece460bf08294124ebbd8d52d42fe47cbc638190acdcff9f91c, 2493012 bytes checked locally. Next use a different external workload to examine whether repeated-use memory decisions transfer beyond grid search.
