# X542: bounded source verification cache under interleaving

[Protocol](../../docs/interleaved-snapshot-cache.md) | [Machine result](result.json) | [Driver](../../tools/x542_interleaved_cache.py)

All six integrity gates pass, as does the separate economic gate for capacity one only. Every one of 16 replays preserves the 196 exact X540 receipts (94 observations, 102 calculations), 98 stale holds, 588 receipt mutants, 10 unresolved turns and sibling forgeries, 24 scoped revocations, 74 current sibling reads and 48 real process exits. Separate corruption controls hold all 432 invalid read/publish/authorize attempts and restore all 72 valid records per capacity.

| Schedule | Single CPU s | Capacity 1 CPU s | Capacity 4 CPU s | Capacity 24 CPU s |
|---|---:|---:|---:|---:|
| Round-robin forward | 2.468 | 1.748 | 1.907 | 1.564 |
| Round-robin reverse | 2.124 | 1.455 | 1.628 | 1.540 |
| Four-turn burst forward | 1.910 | 1.479 | 1.917 | 2.069 |
| Four-turn burst reverse | 1.877 | 1.505 | 1.458 | 1.715 |

Capacity one saves 19.83–31.49% parent plus child CPU across all four fixed cases; capacity four and 24 miss the preregistered 15% minimum in at least one case. All database file totals remain 2,121,728 bytes. Peak serialized cache payload is 10,561 bytes for one, 35,182 for four and 140,508 for 24 (not peak resident memory). Round-robin one-entry still hits 1,487 of 1,710 parent validations because each turn has multiple checked transactions. Four-turn bursts hit 1,625–1,627. More cache capacity is not a dependable economic improvement; timings are one forward and reverse sample and include storage variability. Four planned cache clears are simulated process-local cold-cache events, not parent crashes; actual transaction exits are counted separately. All capacities re-read current raw rows on every request.

The narrow takeaway is to prefer bounded one-entry exact validation reuse over a broad cache for this task shape. It is an experimental typed-runtime optimization, not a guarantee of semantic correctness, arbitrary database tamper resistance, general work efficiency, or deployment readiness. Do not continue capacity tuning on this retrospective bank. Next prioritize independent source-to-address semantic qualification or a new externally grounded task, then plug the narrow optimization into a genuinely new workload under matched controls.

Reproduce on the pinned public [ConvFinQA archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), hash `d764271fae60d81b62e6d58dfc481807ebc8cfbcd633811241723c4a2101072a`:

```sh
curl -fL https://raw.githubusercontent.com/czyssrs/ConvFinQA/cf3eed2d5984960bf06bb8145bcea5e80b0222a6/data.zip -o /tmp/convfinqa.zip
timeout 420 python3 -m tools.x542_interleaved_cache /tmp/convfinqa.zip /tmp/x542-result.json
python3 -m unittest tests.test_x542_cache -v
```

Protocol and implementation published before scoring: `b77261cb1f3168898fd98b9a6fab92788a19cf93`.

Publication verification: 618 tests (617 passed, one skipped), 4,619 corpus records and 61 pinned resources; preregistration, derived artifacts, Markdown links and whitespace checks passed.
