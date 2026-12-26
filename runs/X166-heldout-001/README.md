# X166 — matched stronger hashes and larger frequency reservation

**Cross-corpus registered gate passes.** Both corpora use the same pinned BPE token arrays as earlier experiments; new random training seeds and test windows disjoint from prior windows. This confirms only the specified tiny-model setting, not an independent new corpus or production model.

[Registered protocol](../../docs/ngram-factorized-hash-confirmation-protocol.md) • [WikiText audit](wiki/audit.json) • [TinyShakespeare audit](shakespeare/audit.json)

Five arms, three paired seeds and two exact repeats per corpus. 34 fits, 8,912,896 training-token predictions, 8,192 held-out tokens per fit; 1024-token BPE, D48 three layers, equal shared-table tensor shapes. Strong single hashes use a fixed 32-bit avalanche mix. Dual uses two 768-row banks and sums their vectors scaled by 1/sqrt(2), with two table reads but the same learned table bytes. No raw dataset/model redistribution.

## wiki — primary gate passed

| Arm | Test NLL ↓ | Val NLL ↓ | Model + dict bytes | Full address collision occurrence | Fit + dict s | Batch1 forward ms |
|---|---:|---:|---:|---:|---:|---:|
| separate | 4.82207 | 4.85153 | 871,552 | 99.67% | 5.488 | 0.847 |
| shared_1536 | 4.84015 | 4.86606 | 773,248 | 97.80% | 5.276 | 0.886 |
| reserved1152 | 4.80347 | 4.83246 | 782,464 | 74.15% | 5.205 | 0.839 |
| strong_1536 | 4.83069 | 4.86777 | 773,248 | 97.78% | 5.419 | 0.908 |
| dual_1536 | 4.83473 | 4.85921 | 773,248 | 1.05% | 5.276 | 0.931 |

Primary vs naive shared mean NLL -0.03667; paired changes -0.04435, -0.03473, -0.03094. Mean vs separate -0.01860. Fit+dictionary change -1.3% vs naive shared, peak process RSS 340,427 vs 339,619 KiB. Failed gates: none.
Dual ordered-pair collision rate 1.05%, but component collision rates 99.96%/99.94%. Full address uniqueness does not guarantee that independently learned component updates avoid interference.

## shakespeare — primary gate passed

| Arm | Test NLL ↓ | Val NLL ↓ | Model + dict bytes | Full address collision occurrence | Fit + dict s | Batch1 forward ms |
|---|---:|---:|---:|---:|---:|---:|
| separate | 4.37933 | 4.21694 | 871,552 | 98.93% | 11.091 | 0.939 |
| shared_1536 | 4.42677 | 4.24352 | 773,248 | 95.83% | 8.119 | 0.882 |
| reserved1152 | 4.37418 | 4.21538 | 782,464 | 66.28% | 6.623 | 1.275 |
| strong_1536 | 4.40584 | 4.23740 | 773,248 | 96.00% | 6.399 | 2.517 |
| dual_1536 | 4.38777 | 4.22444 | 773,248 | 0.27% | 6.023 | 0.999 |

Primary vs naive shared mean NLL -0.05259; paired changes -0.04759, -0.06096, -0.04922. Mean vs separate -0.00515. Fit+dictionary change -18.4% vs naive shared, peak process RSS 327,512 vs 324,153 KiB. Failed gates: none.
Dual ordered-pair collision rate 0.27%, but component collision rates 99.85%/99.87%. Full address uniqueness does not guarantee that independently learned component updates avoid interference.

## Interpretation

Reserved1152 uses 98,304 table bytes versus 196,608 separate, and 782,464 model+dictionary bytes versus 871,552 separate (~10.2% lower). This capacity setting is now confirmed under the registered two-corpus criterion. Strong and dual are descriptive controls, not registered winners. A low collision fingerprint rate is not sufficient evidence of language-model quality. Timing includes fit+dictionary only; full context forwards are not KV-cached decode; no inference resident-memory, dollars, or power claim.

Independent evaluator checked 34 model receipts, recomputed disjoint window selection, scalar hash addressing and component collision census; 20 corruptions rejected (10 per corpus) and four exact repeats. Same evaluator independently accounts for receipts rather than independently executing neural forwards.

Next: examine frequency coverage and table optimizer state separately, choose capacity on train/validation rather than selecting after test outcomes, and have a fresh corpus check transfer. For actual implementation on a consumer device, measure end-to-end whole-stack resident memory and accepted-task latency before combining with KV compression or offload.

## Reproduce

```sh
python -m tools.x166_run wiki PRIVATE_A runs/X160-heldout-001/tokenizer-a.json OUT/wiki/separate-163.json separate 163
# all five arms and seeds 163,179,191 on both corpora; repeat shared_1536/reserved1152 seed163
python -m tools.x166_audit wiki RAW PRIVATE_A runs/X160-heldout-001 OUT/wiki
python -m tools.x166_audit shakespeare RAW_SH PRIVATE_SH runs/X165-heldout-001 OUT/shakespeare
```

See [source manifest](source-manifest.json) for exact prior tokenizer-manifest hashes and [protocol](../../docs/ngram-factorized-hash-confirmation-protocol.md) for all gates.
