# X58: learned path proposal in a checked runtime

Registered [protocol](../../docs/learned-grid-proving-ground.md) at `12bdce17ade8c1143b5f434eb6a7d6068ff91bfa`; code frozen at `45bdae2da0d89d89b7dabca39c3db7ae911b0a27`; fitted model/dev hash frozen at `f1bebdd26d2f734c613c1bf8329246b8eba7cdfd` before generating test maps. Python 3.12.16, scikit-learn 1.8.0, NumPy 2.3.5, one CPU thread. 240 train maps (18,017 reachable-cell labels), 80 dev, 240 disjoint generated test maps. Setup 0.139 s, fit 1.788 s; 1,556,989-byte model (399,168 bytes gzip). Independent refit reproduced exact pickle hash; only locally generated model is loaded.

| Policy | Sparse valid / optimal | Dense valid / optimal | Sparse expansions | Dense expansions | Median seconds sparse/dense |
|---|---:|---:|---:|---:|---:|
| Manhattan greedy | 107/90 | 86/77 | 0 | 0 | .00340/.00276 |
| Learned greedy | 116/111 | 92/84 | 0 | 0 | .24563/.20384 |
| Greedy cascade | 120/120 | 120/120 | 467 | 1081 | .00666/.00489 |
| Learned cascade | 120/120 | 120/120 | 287 | 967 | .25015/.20988 |
| Exact A-star | 120/120 | 120/120 | 1009 | 1430 | .00262/.00327 |
| Learned tie-break | 120/120 | 120/120 | 958 | 1412 | .21324/.20358 |

Every denominator 120. Distinct metrics: expansions omit greedy steps, inference and feature computation; compare elapsed including these stages. Learned greedy improved feasible paths from 193 to 208; learned cascade avoided 26 exact fallbacks versus greedy cascade (75 vs 101), yet direct A-star solved all 240 optimally and was about 70x faster than learned tie-break across the two median batches. Learned tie-break reduced expansions by 69/2439 (2.8%) but did not earn its compute. No justification for routing this small structured problem to a model. All cascades met the registered 15% bound and happened to be optimal.

**Runtime integration:** model SHA was bound in each typed job payload; actual trained predictor supplied 24 work artifacts to X56/X57. Six goal rotations withheld fresh releases, two invalid proposals were rejected then exactly solved, 18 valid fresh releases, zero stale/invalid releases, 58 modeled credits (29 each team), no holds, 0.094 s local integration. This is a local trusted callback, not a real provider or power measurement. In contrast to the quality-bounded cascades, runtime path contract checks feasibility only, not optimality.

The independent auditor checks 1,440 policy outcomes, 240 shortest reference lengths, both mixes' disjoint hashes, every runtime charge/receipt, each semantic release/replay, and rejected seven corruptions. Source maps and prediction outputs are retained in compressed report slices; no model binaries committed. The model can be regenerated with the exact same hash in this environment. AlphaXiv lookup for the named related paper returned no candidate; this run is an original controlled experiment, not a literature reproduction.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=.
python3 benchmarks/learned_grid/evaluate.py fit /tmp/x58
sha256sum /tmp/x58/model.pkl
python3 benchmarks/learned_grid/evaluate.py test /tmp/x58
python3 benchmarks/learned_grid/verify.py /tmp/x58/report.json
cat runs/X58-dev-001/report.part*.gz.b64 | base64 -d | gzip -d > /tmp/x58-stored.json
sha256sum /tmp/x58-stored.json
python3 benchmarks/learned_grid/verify.py /tmp/x58-stored.json
```
Model SHA-256 `2f6d2e591ace3ea026ddab0542d2716404f433d6c4ee6b08f179118401af359a`; stored report SHA-256 `0d166fe933fb12106a0ae4975b58f0396daf9469a2dcceaaf0f71314ad70cb62`. Elapsed varies. Generated solvable 10x10 grids only; not general planning, tested real-world navigation, external benchmark, measured watts, currency, or full system cost. Next: choose a problem where exact solver is expensive, calibrate routing on a separate family, or improve runtime with measured per-stage counters rather than fixed credits; use exact solver by default for this workload.
