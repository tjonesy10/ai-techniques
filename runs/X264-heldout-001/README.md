# X264: untouched cooperative planning confirmation on new contexts

[Protocol](../../docs/tandembench-va-fresh-protocol.md), freeze `c544d7c0abdc6b77c9c058532f24d4bfd13ed001`. Next12 sorted short-horizon VA hashes (previous 12 excluded); 96 presentations. Same frozen BFS and A*, identical 3,000 expansions per context. Possible overlap with prior DA worlds. No answer keys in candidate; binary retained/removed score, not exact retained choice.

| Policy | Correct/96 | Coverage | All-eight pairs | Expanded | Candidate CPU |
|---|---:|---:|---:|---:|---:|
| Always meta or fastest concrete | 48 each | 96 | 0/12 | n/a | n/a |
| BFS | 16 | 16 | 2/12 | 31,980 | 6.751 s |
| A* | 64 | 64 | 8/12 | 16,387 | 4.401 s |

Fresh result passes **9/11 gates**. Missed 75% coverage and 70% overall (both 66.67%). Conditional correctness 100% for both, no false meta. Retained/removed A* 32/48 each, all16 BFS answers retained, both BFS exact optima matched. BFS capped10, A* capped4; solved A* lengths 5,7,7,7,12,10,16,7. A* checked581,728 vs1,122,711 joint pairs, 48.2% less; discovered29,898 vs54,981. Expansions fell48.8%, candidate CPU34.8%, RSS effectively unchanged (103680 vs104064 KiB). Candidate+audit CPU9.839 vs15.188s. Independent alternate physical kernel matched every search and concrete plan receipt for each arm (576 total plan timings); replayed all10 witnesses. Audit CPU8.436/5.438s BFS/A*, wall8.490/5.488s and peak107648/107284 KiB. Source meta metadata matched all96. Both repeats identical. No model or power measurements.

This is evidence of transfer of ordering gains, not perfect general planning. Cap failures remain in denominator; two capped contexts have initial heuristic zero and two have nonzero initial bounds. Consider admissible lower-bound certificates or concrete-plan upper bounds, independent proof of bounds, and a preregistered resource-scaled test. No tuning on these contexts as if held-out.

```sh
python -m tools.x264_tandem_fresh bfs /tmp/tandem-verification-inputs.jsonl /tmp/x264-bfs.json
python -m tools.x264_tandem_fresh astar /tmp/tandem-verification-inputs.jsonl /tmp/x264-astar.json
python -m tools.x264_tandem_fresh audit-bfs /tmp/tandem-verification-inputs.jsonl /tmp/tandem-verification-answers.jsonl /tmp/x264-bfs.json
python -m tools.x264_tandem_fresh audit-astar /tmp/tandem-verification-inputs.jsonl /tmp/tandem-verification-answers.jsonl /tmp/x264-astar.json /tmp/x264-bfs.json 6c3e4cd675738bc3e383d712958e9e7bc6985a63d177831abd6e5da1a5b75193
```
