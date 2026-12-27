# X377: Evidence packet withdrawal across real ledger dependencies

Frozen implementation 2c3135e4b0f665ae0ca6139e04bd80bbb1efe45c. The fixture derives paper/result/technique and completed run relationships from the actual repository, then adds explicit synthetic cycles and alternatives. It demonstrates structural packet readiness only, **not scientific claim truth or research-question closure**.

| Outcome | Seed 37701 | Seed 37702 |
|---|---:|---:|
| Mutations | 120 | 120 |
| Derived nodes | 1,559 | 1,559 |
| Independent node-event checks | 187,080 | 187,080 |
| Full route evaluations | 797,067 | 797,101 |
| Reverse-cone evaluations | 9,591 | 9,436 |
| Reverse-cone false/missed statuses | 0 / 0 | 0 / 0 |
| Stale cached false statuses | 239 | 246 |
| Addition-only false statuses | 239 | 246 |
| Full CPU seconds | 0.330 | 0.376 |
| Cone CPU seconds incl index | 0.068 | 0.080 |

Both campaigns passed the structural correctness and 30% route-evaluation reduction gates (98.8% fewer evaluations). A deliberately corrupted report was rejected. End-to-end process wall 0.910/1.036 s includes all four arms and large raw report serialization, not individual arm overhead. Peak process RSS 21,824 KiB before output serialization; not an arm-specific measurement. Frozen graph and exact source availability flags are trusted synthetic controls; no model, remote effects, or inference power. Raw traces (~18 MB each) reproducible locally; hashes in report. Future work: durably store route revision and verification receipts; test independently proven content withdrawal and incremental topology changes. Nothing here establishes scientific content or production crash guarantees.

Reproduce:
```sh
python tools/x377_routes.py run benchmarks/evidence-routes/x377-v1.json 37701 /tmp/x377-a.json
python tools/x377_routes_audit.py benchmarks/evidence-routes/x377-v1.json /tmp/x377-a.json
# repeat with seed 37702
```
