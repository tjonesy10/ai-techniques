# X165 — independent text corpus transfer

**Primary preregistered gate fails.** Frequency reservation reduces collisions and improves average held-out loss compared with equal-capacity naive hashing, but the X160 primary setting (768 reserved rows) does not consistently transfer to a different genre. It improves one of three paired seeds and is 0.02278 nats worse on average than separate per-layer tables (margin 0.02). Preserve the negative replication.

[Registered protocol](../../docs/ngram-independent-text-transfer-protocol.md) • [audit](audit.json) • [X160](../X160-heldout-001/README.md)

TinyShakespeare pinned source and split reference; reimplemented 90/5/5 character split, independent 1,024-token train-only BPE derivations byte-identical. 411,158 train / 24,516 validation / 24,905 test tokens. Tokenizer derivation 0.875s and 0.913s respectively. Same model, 512×8×64 updates, new paired seeds 137/149/157, two exact repeats, 14 fits and 3,670,016 training-token predictions. Each model evaluated on 8,192 heldout test tokens. No raw text, token arrays, tokenizer or trained models published.

| Arm | Test NLL ↓ | Val NLL ↓ | Table bytes | Model + dict bytes | Test colliding input occurrence | Mean fit + dict s | Batch1 forward ms (seed mean median) |
|---|---:|---:|---:|---:|---:|---:|---:|
| separate | 4.30251 | 4.24382 | 196,608 | 871,552 | 98.75% | 5.593 | .817 |
| shared_1536 | 4.34064 | 4.26920 | 98,304 | 773,248 | 95.89% | 5.420 | .793 |
| reserved768 (primary) | 4.32529 | 4.24686 | 98,304 | 779,392 | 69.48% | 4.930 | .828 |
| reserved1152 (exploratory) | 4.30002 | 4.23400 | 98,304 | 782,464 | 65.20% | 5.767 | .909 |

Primary paired loss deltas vs shared: +.00703/−.06121/+.00811. Mean −.01535 passes improvement; per-seed criterion fails (1/3). Mean vs separate +.02278 fails .02 margin, 2/3 seeds within margin. Table is half separate, model+dictionary −10.57%, fit+dictionary −9.0%, process RSS +0.60% vs shared (mean ~326,764 vs 324,801 KiB). Exact repeated model/source/token receipts and 14 independently checked model receipts; 10 corruptions rejected. Full-context batch-one timing is not decode throughput.

Exploratory reserved1152 wins all three paired seeds vs naive shared (−.00673/−.09516/−.01999), mean −.04063 and −.00249 vs separate; half table and ~10.2% lower model+dictionary than separate, fit+dictionary +6.4% vs shared. Do not call it confirmed: it was an exploratory arm. The corpus-dependent capacity split matters; collision improvement alone does not guarantee quality.

**Next:** preregister reserved1152 as primary on fresh seeds and disjoint test windows, compare with a stronger single hash and a two-hash factorized table at the same parameter capacity. Freeze both WikiText and TinyShakespeare source arrays and report per-corpus results rather than averaging away failures.

## Reproduce

```sh
python -m tools.x165_prepare SOURCE PRIVATE_A OUT/tokenizer-a.json
python -m tools.x165_prepare SOURCE PRIVATE_B OUT/tokenizer-b.json
python -m tools.x165_run PRIVATE_A OUT/tokenizer-a.json OUT/separate-137.json separate 137
# all four arms across 137,149,157; seed137 shared_1536 and reserved768 repeat
python -m tools.x165_audit SOURCE PRIVATE_A OUT
```

Use the [source manifest](source-manifest.json) and locked runtime torch 2.8.0+cpu, NumPy 2.3.5 and tokenizers 0.22.2. The original text is independent of WikiText but tiny, one genre, and source-level overlap has not been exhaustively checked.
