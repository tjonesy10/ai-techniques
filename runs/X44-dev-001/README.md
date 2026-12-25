# X44-dev-001: origin-aware evidence transport

Frozen preregistration: 6f92761b29be1c43efb9f9d202fc9327be0f32d2. Python 3.12.16, deterministic 64 authored synthetic worlds, 384 policy outcomes. No model inference or real agent calls. First shell invocation failed because GNU time was absent; evaluator did not start. Re-ran unchanged with shell time: evaluator 0.126 s total, verifier 0.043 s; no per-policy timing or RSS. Power, actual dollars, network latency unknown.

| Policy | Correct /64 | Short notes bytes | 256-char notes bytes | Messages per stratum |
|---|---:|---:|---:|---:|
| Naive full | 8 | 75,204 | 214,468 | 512 |
| Text dedup | 24 | 75,204 | 214,468 | 512 |
| Exact flat | 64 | 75,204 | 214,468 | 512 |
| Inventory flat | 64 | 114,432 | 139,008 | 1,472 |
| Exact nested | 64 | 134,856 | 413,384 | 752 |
| Inventory nested | 64 | 215,048 | 317,448 | 2,192 |

Inventory flat cuts 448/552 record deliveries per stratum (81.2%), but bytes **increase 52.2%** for short notes and decrease 35.2% for padded notes. Nested inventory increases short bytes 59.5% and decreases long bytes 23.2% vs nested full; flat exact wins on short notes and flat inventory on long notes. Nested transport always costs more on these fixtures because there is no parallel workload/locality benefit represented. Three-message handshake adds round trips. Thus preregistered broad efficiency criterion fails despite correct results. With short notes, simple exact full is best.

All four exact policies produce gold on 64/64 worlds with the trusted manifest: deduplicating by canonical origin and revision permits independent equal-text observations, rejects stale/tampered data, and holds when a required current unit is missing. Naive counts repeated shared evidence; text dedup cannot establish independence or supersession. Exact outcomes are conditional on the pre-known authentic manifest and complete authority, not proof of arbitrary evidence truth or malicious transport. Display notes are irrelevant to decisions; real note length and byte composition unknown. Both transports serialize full JSON payload and control frames; no compression or network framing. The independent verifier checks labels, row coverage, per-edge message totals and field consistency; byte totals are instrumented by the simulator, not independently reserialized from packet logs. Five deliberate corruptions rejected. One timing batch only.

Reproduce:
```sh
python3 benchmarks/team_evidence/evaluate.py > /tmp/x44.json
python3 benchmarks/team_evidence/verify.py /tmp/x44.json
```
Archived receipts are compact JSON of the same rows; verifier output exactly matches the saved metrics. Next compare batched inventories, short digest references with collision checks, adaptive send-all vs inventory selected by byte budget, and a real externally held-out evidence task. Preserve full origin/version-aware acceptance; no counting votes as provenance.
