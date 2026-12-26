# X203: learned + symbolic graph combinations transfer, but small-budget gain misses threshold

**Verdict: 3/4 gates.** Fresh MuSiQue-Ans development: numeric+two-hop graph retrieves all annotated paragraphs on 697 vs 658/2,417 for the strongest preregistered single component (two-hop graph) under 4,096 bytes: +1.61pp, below the +3pp gate. Byte budget and 3/4-hop noninferiority pass, independent audit passes. At the descriptive larger 8,192-byte cap, hybrid2 reaches 1,487/2,417 versus the best component numeric1,361 (+5.21pp). No post-hoc primary substitution. A cheap graph is again useful: at 4KB one-hop graph beats title 656 vs535 (+5.01pp). Adding a second graph expansion alone improves by just 2 at 4KB and 11 at 8KB.

## Design

[Protocol](../../docs/compositional-bridge-hybrid-protocol.md), registration `94d4b004a30b47dff5cadfb9887d2d4da9bf5cf8`, code freeze `8a2ba56c4f3819006524b668d5c190d5dbe9dc62`. [MuSiQue paper](https://arxiv.org/abs/2108.00573v1), [author repository raw official files](https://github.com/StonyBrookNLP/musique/tree/922ac98f19a201998dbdae6d7f2887a5258dbdeb), CC BY4.0. All 2,417 answerable dev questions eligible; 48,315 valid paragraphs, 6,404 annotated supporting paragraph indices. 1,252 two-hop, 760 three-hop, 405 four-hop. Ranker sees only question_text and context title/paragraph text, raw order; never decomposition, answers, original retrieval scores, or support flags. Group identical titles, map selected coordinates back to original index. X200 model exact pre-existing coefficient hash; no target fitting. X201 title edges first-hop, bounded second-hop with decayed propagation, and hybrid sigmoid numeric score + symbolic strength. Neither model nor graph is evidence authority.

| Policy | Cap B | Complete support | 2-hop | 3-hop | 4-hop | Mean F1 | Actual bytes all questions |
|---|---:|---:|---:|---:|---:|---:|---:|
| flat | 4096 | 440/2417 (18.20%) | 366/1252 | 59/760 | 15/405 | 0.2621 | 9,663,361 |
| flat | 8192 | 1078/2417 (44.60%) | 702/1252 | 282/760 | 94/405 | 0.2175 | 18,757,928 |
| title | 4096 | 535/2417 (22.13%) | 407/1252 | 114/760 | 14/405 | 0.2834 | 9,665,645 |
| title | 8192 | 1160/2417 (47.99%) | 736/1252 | 326/760 | 98/405 | 0.2249 | 18,774,266 |
| numeric | 4096 | 545/2417 (22.55%) | 419/1252 | 108/760 | 18/405 | 0.2972 | 9,701,515 |
| numeric | 8192 | 1361/2417 (56.31%) | 847/1252 | 399/760 | 115/405 | 0.2393 | 19,111,539 |
| rich | 4096 | 544/2417 (22.51%) | 446/1252 | 80/760 | 18/405 | 0.2891 | 9,695,470 |
| rich | 8192 | 1418/2417 (58.67%) | 884/1252 | 399/760 | 135/405 | 0.2390 | 19,096,190 |
| graph1 | 4096 | 656/2417 (27.14%) | 512/1252 | 126/760 | 18/405 | 0.2963 | 9,669,701 |
| graph1 | 8192 | 1307/2417 (54.08%) | 828/1252 | 368/760 | 111/405 | 0.2327 | 18,804,919 |
| graph2 | 4096 | 658/2417 (27.22%) | 512/1252 | 126/760 | 20/405 | 0.2973 | 9,669,318 |
| graph2 | 8192 | 1318/2417 (54.53%) | 829/1252 | 372/760 | 117/405 | 0.2333 | 18,805,839 |
| diverse | 4096 | 533/2417 (22.05%) | 405/1252 | 114/760 | 14/405 | 0.2832 | 9,665,690 |
| diverse | 8192 | 1160/2417 (47.99%) | 736/1252 | 326/760 | 98/405 | 0.2249 | 18,773,992 |
| hybrid1 | 4096 | 694/2417 (28.71%) | 535/1252 | 138/760 | 21/405 | 0.3131 | 9,703,321 |
| hybrid1 | 8192 | 1473/2417 (60.94%) | 921/1252 | 428/760 | 124/405 | 0.2457 | 19,114,648 |
| hybrid2 | 4096 | 697/2417 (28.84%) | 535/1252 | 140/760 | 22/405 | 0.3143 | 9,703,407 |
| hybrid2 | 8192 | 1487/2417 (61.52%) | 921/1252 | 435/760 | 131/405 | 0.2466 | 19,114,996 |

At 4KB hybrid2 wins 126 and loses 87 versus graph2; bytes +0.353%, 3-plus-hop group 162/1,165 vs146 (13.91% vs12.53%). At 8KB hybrid2 1,487 beats numeric1,361, graph2 1,318 and descriptive rich1,418, but four-hop absolute complete coverage still only 131/405. Oracle budget feasibility and each method's gold recall are in aggregate audit. The richer learned ranker gains at larger cap but underperforms numeric slightly at 4KB, showing scope/budget sensitivity. Extra graph exploration: 126,727 first-hop title tests, 1,470 matched edges, 1,004 graph-active questions; 18,585 second-hop title tests, 304 edges across 209 questions, 156 newly reached document instances. Additional propagation therefore small but nonzero. Weak multi-hop retrieval is still a bottleneck; explicit question decomposition might improve, but would require a model predicting it without oracle decomposition, evaluated separately on held-out work.

## Compute and verification

CPU system Python NumPy2.3.5, SciPy1.17.0, sklearn1.8.0 import only; no fit. Shared index/feature time 10.473/9.677 s; title rank/select 0.032/0.029 s, graph1 0.426/0.384 s plus graph2 extra0.214/0.194s, numeric0.611/0.568s, hybrid2 extra0.036/0.032s (needs all predecessor work); all-method total14.329/13.098s; peak RSS186,272/186,392 KiB. Shared preparation includes all features; not independent policy latency. Audit13.042s, 386,520 verified source-relative score values, 43,506 policy-budget outcomes; independent raw-order map, frozen features/linear logits, distinct token matching and two-hop propagation, byte budget and gold set checking; six deliberate corrupt receipts rejected and exact repeats. Evidence coverage, not answer correctness or verified inference; no dollar or energy claim.

[Aggregate audit](audit.json), [source manifest](source-manifest.json), [first timing](first-timing.json), [repeat timing](repeat-timing.json). Recreate pinned [X200 model](../X200-heldout-001/README.md), use official raw author dataset from [pinned repo](https://github.com/StonyBrookNLP/musique/tree/922ac98f19a201998dbdae6d7f2887a5258dbdeb), exact raw JSONL hash. From repository root:
```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m tools.x203_run /tmp/musique /tmp/x200-local/first/model.json /tmp/x203-local/first
python -m tools.x203_run /tmp/musique /tmp/x200-local/first/model.json /tmp/x203-local/repeat
python -m tools.x203_audit /tmp/musique /tmp/x200-local/first/model.json /tmp/x203-local/first /tmp/x203-local/repeat /tmp/x203-local/audit.json
```
