# X510 development: exact dynamic report dependency cache

[Frozen protocol](../../docs/dynamic-report-dependency-protocol.md), published before scoring at `53c27e701cbd2cf75116f51c88ee190be0b13763`. 64 fresh synthetic histories, 16 lines, 12 snapshots, 12,288 decisions per arm. The input contract is independently specified in advance; there is no model-generated semantic proposal. This is a local mechanism test, not an external benchmark or deployed permission system.

## Results

| Strategy | Exact receipts | Incorrect releases | Recalculated reports | Total logical source reads | Arm CPU seconds | Max serialized final cache bytes |
|---|---:|---:|---:|---:|---:|---:|
| Full AST | 12,288 | 0 | 12,288 | 49,152 | 0.103558 | 0 |
| Static closure | 12,288 | 0 | 8,448 | 171,776 | 0.120718 | 9,191 |
| Active path | 12,288 | 0 | 5,888 | 92,160 | 0.119661 | 6,759 |
| Value-only control | 9,856 | 2,432 | 4,096 | 77,824 | 0.057951 | 6,183 |

The active path preserves all current and held receipts and reuses work without depending on the inactive branch. It recalculates 30.30% fewer reports and reads 46.35% fewer logical fields than static closure. But full recomputation remains cheaper: active reads 87.5% more fields and takes 1.16x as much CPU. All three exact arms hold the same 640 unavailable reports. The value-only cache has 2,048 incorrect same-number receipts and 384 invalid releases during the stage-6 access revocation. A return value is not a sufficient recurrent state. The branch selector and active source revision identities matter even when the arithmetic value does not change.

Five of six frozen gates passed; the CPU gate failed, so **no adoption** for this operating point. No neural inference, weight programming, learned semantic binding, physical power or generalization claim. Same-source synthetic snapshots, immutable pre-approved contract and whole receipt comparisons are assumed; no claims about independently validating reality, permission enforcement or concurrent transaction safety.

The independent written-formula oracle reconstructs every result and active dependency without calling the AST walker or candidate cache. It shares the deterministic fixture generator, not candidate logic. All 46,592 deliberately altered active release receipts were different from the expected source-bound receipts. All four raw receipt streams repeated byte-identically. Whole run peak RSS 32,272 KiB is shared process peak; per-arm CPU includes fixture generation, cache validation, receipt objects, and final cache serialization, but excludes writing receipt files. Logical reads count a second stamp acquisition on writes; this is an avoidable cost, not I/O timing. Cache footprint is the maximum serialized **final** per-history cache (not measured peak live memory). See [timings](timings.json), [audit](audit.json), [repeat timings](repeat-timings.json) and [receipt manifest](receipt-manifest.json). Full raw streams are reproducible from frozen code; the manifest retains exact SHA-256/size and diagnostic examples rather than committing more than 12 MB of generated data.

## Reproduce

From repository root, run:
```sh
python -m tools.x510_dynamic_dependencies /tmp/x510-run
python -m tools.x510_verify /tmp/x510-run
python -m tools.x510_dynamic_dependencies /tmp/x510-repeat
for arm in full static active value_only; do
  cmp /tmp/x510-run/$arm.jsonl /tmp/x510-repeat/$arm.jsonl || exit 1
done
sha256sum /tmp/x510-run/*.jsonl
python -m unittest discover -s tests -p test_x510_dynamic_dependencies.py -v
```

Next: keep direct evaluation for cheap operations. Test genuinely expensive shared subgraphs with an independently complete, revision-bound change journal and compiled dependency fan-out; include journal acquisition, missed-event and authorization controls. Never infer a correct change set solely from an unchanged report number. Only after a measurable symbolic win consider compiling the same semantics into looped weights and comparing with ordinary execution.

Repository checks: corpus 4,433 records, preregistrations, 61 pinned resources, Markdown links, findings/frontier/site regeneration and diff check all pass. Full offline regression with pinned requirements ran 541 tests, 540 passed and one optional test skipped. Three X510-specific tests passed.
