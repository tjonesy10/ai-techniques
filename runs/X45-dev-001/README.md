# X45-dev-001: contract-first projection beats generic adaptive relay

Frozen protocol at f12a9f6231676869346ad6dfe052ff368718ad34; Python 3.12.16; 192 new synthetic worlds, 960 decisions, zero model calls. Evaluator 0.418 s total, initial full verifier 0.151 s. Same five policies receive the same current authority manifest at decider. All 960 decisions match gold, including withholding when current evidence or required body is missing/corrupted. 80 packet sample audits independently reconstruct decisions and byte counts; six corruptions rejected. Full packet samples included with all result receipts.

| Policy | Decision-only bytes (96 worlds) | Required audit-body bytes (96 worlds) | Decision-only messages | Audit messages |
|---|---:|---:|---:|---:|
| Full | 675,336 | 888,672 | 1,184 | 1,184 |
| Projected direct | 358,696 | 888,672 | 1,184 | 1,184 |
| Sequential inventory | 688,976 | 1,268,256 | 3,360 | 3,360 |
| Batched inventory | 668,856 | 1,248,136 | 2,488 | 2,488 |
| Adaptive | 380,456 | 1,034,740 | 1,184 | 1,836 |

Contract projection saves **46.9% of bytes** when bodies are optional (all 96 decisions preserved), and appropriately saves nothing when bodies are required. Adaptive is 6.1% larger than projection in decision-only (mixed-frame wrapper), and 16.4% larger in audit overall. Adaptive beats full on repeated required bodies with padding 128 or 384, tying batch inventory, but loses on every independent-audit stratum and small repeated bodies. 16 strata in total; projected direct is cheapest in 14 (including ties with full); adaptive/batch tie cheapest in two. Broad preregistered efficiency criterion fails. Per-world byte winners (ties count for each): projected 167/192, full 71, batch 25, adaptive 22. Sequential inventory never wins.

Example cost sensitivity (scenario only, no monetary estimate): in audit/overlap/padding384 the batch/adaptive policy spends 70,505 rather than 129,314 bytes (45.5% fewer) but 202 rather than 148 messages. Given a hypothetical additive objective byte-price × bytes + message-price × messages, batch wins only if the relative per-message charge is under 1,089.1 byte-equivalents (128-padding: 207.3). This ignores latency, setup and compute; actual dollars/power unknown. On independent evidence, no duplicates to exploit, so offer/handshake is wasted work. The next allocator must learn/observe *overlap or reuse*, not just payload size. Default to projection plus direct send; turn on batch offer only with an evidenced repeat-rate and budget.

## Reproduce

```sh
python3 benchmarks/adaptive_evidence/evaluate.py > /tmp/x45.json
python3 benchmarks/adaptive_evidence/verify.py /tmp/x45.json
# exact archived full receipts and 80 packet traces:
python3 -c 'import gzip,base64,pathlib;print(gzip.decompress(base64.b64decode(pathlib.Path("runs/X45-dev-001/audit-and-receipts.json.gz.b64").read_bytes())).decode(),end="")' > /tmp/x45-archive.json
python3 benchmarks/adaptive_evidence/verify.py /tmp/x45-archive.json
```

Archived gzip/base64 is just lossless storage; its size is not the protocol traffic metric. Reverified exact archive decompression and metrics equality. All other byte sums are instrumented, not independently packet-audited. Manifest is an oracle of trusted current provenance, not a solution for verifying arbitrary claims; no language generation, real team coordination, encryption, network, protocol compression or measured power. Cases are correlated designed fixtures; no external validity. Shift to external hidden-profile evidence tasks and actual independent evidence assessment before interpreting this as agent quality.
