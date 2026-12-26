# X229: fresh 84-day workflow transfer

**4/4 gates.** Neither reducer nor durable worker tuned after X229 registration. Two fresh seeds (271828 and 314159), each 84 business days, from the same pinned author generator. Three public 14-day tapes reproduced byte-identically. Independent author EFSM reference frozen along with synthetic signed fixtures and authenticated block index before candidate execution. Unchanged X215 text parser/reducer exactly matches every reference receipt. All three durable policies (K1 clean, K8 clean, K8 interrupted) match the independently reconstructed reference and actual SQLite tables.

| Census item | Count | Result |
|---|---:|---|
| Canonical receipts | 17,457 | All exact |
| Inbound observations / accepted nonces | 17,289 | All exact |
| Acceptance receipts | 17,849 | All exact |
| Planned intents | 14,534 | All exact (14,401 responsive + 133 proactive) |
| Report rows / cutoffs | 22,274 / 168 | All exact |
| Case states / closures | 1,175 / 863 | All exact |
| Invalid / duplicate inputs | 448 / 112 | All rejected/suppressed |
| Attachment filename receipts | 2,762 | All exact |

| Policy | Whole harness wall | Source read bytes | Actual process exits | Retry count |
|---|---:|---:|---:|---:|
| K1 uninterrupted | 5.319 s | 13,864,048 | 0 | 0 |
| K8 uninterrupted | 4.761 s | 13,864,048 | 0 | 0 |
| K8 interrupted | 6.041 s | 15,932,553 | 24 | 83 |

All six rejected acknowledgement controls; six postcommit exits recover missing acknowledgement ranges. Maximum eight replayed inputs per crash, including failed attempt. K8 clean 10.5% faster in this run; single measured pair, not a statistically established advantage. Final DB 26,398,720 bytes. Index setup 0.175s, 13,825,978 bytes + 38,070 index bytes; reference/text timing separate. Parent harness RSS includes scoring truth for cut selection, not deployed memory. Typed signed observations intentionally constructed from author events; this is a test of the bounded closed-template policy and durable execution architecture across unseen seeds and longer horizon, **not** general-language understanding, cross-domain transfer, real authorization, actual effect delivery, or power measurement. No actual communications.

[Protocol](../../docs/vendor-fresh-durable-transfer-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json). Registered f706ca98f50529f56fff46f90fd8becbccd9f55c; frozen 6225d4b18105e5558a606830c01d2e7ea80e9060; source pin 430e339172556fd6fe7739006ef2278420cb2d38.

```sh
m=runs/X229-heldout-001/source-manifest.json; d=/tmp/x229; mkdir -p "$d"
env -i PATH=/usr/bin:/bin "$(command -v python)" -I -S tools/x216_prepare.py /path/to/pinned-source /path/to/pinned-tapes "$m" "$d/gen"
env -i PATH=/usr/bin:/bin "$(command -v python)" -I -S tools/x215_reference.py "$d/gen" "$m" "$d/ref" fresh
python -m tools.x229_prepare "$d/ref" "$d/prepare"
python -m tools.x226_index "$d/prepare/visible.json" "$m" "$d/index"
python -m tools.x215_run "$d/ref/visible.json" "$d/text"
for k in 1 8; do python -m tools.x227_run "$d/prepare" "$d/ref" "$d/index" "$m" "$d/clean-$k" clean "$k"; done
python -m tools.x227_run "$d/prepare" "$d/ref" "$d/index" "$m" "$d/crash-8" crash 8
python -m tools.x229_audit "$d/ref" "$d/prepare" "$d/text" "$d" "$d/audit.json"
```

Registration bookkeeping: the standalone registration was committed before measurement (commit above). The canonical ledger row was imported afterward from that unchanged registration because the original append was omitted; its canonical hash is separate from the original protocol SHA-256.
