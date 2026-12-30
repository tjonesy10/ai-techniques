# X513: reusable arithmetic, freshly bound evidence

**Result: 5/6 frozen gates; no economic adoption.** [Preregistration](../../docs/public-vintage-calculation-rebind-protocol.md) was published before selected source values were read (commit 4dc0d24a54d992224f775ad77970e84e5cdc9fd9). Both direct and persistent arms parsed the newly pinned Federal Reserve HTML and generated 1,872 decisions each, in each of two full runs. This is public-source structure transfer to a local prototype, not a deployment or a model test.

| Measure | Stage-local direct | Durable content cache |
|---|---:|---:|
| Exact decisions per run | 1,872 / 1,872 | 1,872 / 1,872 |
| Recalculations per run | 610 | 298 |
| Calculation cache hits | 326 | 638 |
| Safe new-current reuse from first stage | 0 | 14 |
| Cross-base index reuse | 0 | 0 |
| First full local CPU seconds | 0.076459 | 0.066632 |
| Repeat full local CPU seconds | 0.049528 | 0.048229 |
| Final DB bytes | 794,624 | 847,872 |

The 51.1% reduction in arithmetic calls bought only 12.9% first-run and 2.6% repeat CPU reduction, below the required 20% both times. Only 14 of the 156 new-current typed requests safely reused a previous calculation; many savings are historical replays. Full source acquisition from disk, parse, SQLite and receipt serialization count; network download excluded. Peak process RSS 31,224 KiB. CPU measurements are small, single-machine, and not evidence of robust latency gain.

An independent source parser and receipt oracle agreed; the audit rejects 312 stale current receipts per stream, preserves all 156 old historical receipts after revision, and distinguishes all 1,716 one-field mutants from the intended fresh receipt. These are offline equality checks of complete receipt semantics, not adversarial live access-control tests. The initial audit constructed its stale/mutation inputs from the oracle itself; after noticing this implementation defect, we corrected it to use actual generated receipts, replayed each arm for audit only and verified the original stream digest and all counts. Primary timing and thresholds remain unchanged. The original implementation SHA is retained in initial-audit-implementation.sha256; corrected audit outputs are in audit-replay.json.

Raw acquisitions differ from the December 28 X445 hashes. We do not claim exact reproduction of X445. The new pins are frozen in the protocol; its source structure and 20 previously known development growth values match. The compressed public release HTML here preserves exact bytes and avoids requiring a mutable live archive on rerun. The gap is a simulated ingestion delay around a real revision announcement; sums/medians are descriptive operations only, not an official aggregate or investment advice.

## Reproduce

From repository root (lxml required):
```sh
mkdir -p /tmp/x513-replay
for f in nov dec revision; do gzip -dc "runs/X513-dev-001/sources/$f.html.gz" > "/tmp/x513-replay/$f.html"; done
python -m tools.x513_public_rebind /tmp/x513-replay /tmp/x513-result.json
python -m unittest discover -s tests -p test_x513_public_rebind.py -v
```

Timing will vary; exact semantic digest should be 7192f727a5d4fc30d1b75573146d3f9ac7fffcab5ad93826d369cad24aa7e3a0. Retain the direct implementation for cheap arithmetic. Test reuse only on materially expensive, repeated operations with real source revisions and independently verified dependencies; archive source bytes and treat current authority separately from a cached result. No power measurements or paid compute.

Verification: 549 unit tests passed, one skipped (550 total), including all four new targeted tests. Corpus (4,447 ledger records), preregistration, 61 resource pins, Markdown links, regenerated findings/frontier/site, and git diff whitespace checks passed. The full suite uses pinned requirements; original experiment used installed lxml 6.1.1 as recorded.
