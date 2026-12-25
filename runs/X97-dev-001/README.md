# X97 development run: learned recurrent memory

**Registered gate failed.** Width32 improved over last-16 replay at length256 (288/384 vs 230/384, +15.10pp), but exact full-state accuracy fell from 334/384 (86.98%) at training length16 to 288/384 (75.00%) at length256; width8 scored 14/384 (3.65%) at length256. Explicit overwrite achieved 384/384 at every length using eight bytes and no training. Width32 at length256 cost 14,656 weight bytes plus 256 hidden bytes vs eight state bytes and 5.184ms vs .931ms for 128 streams, median of seed medians. At length16 halfway reset dropped width32 to 144/384; at length256 reset had identical outcomes, consistent with frequent overwrite, not proof of long retention. Prefer exact registers for defined state, reserving learned latents for genuinely ambiguous inputs.

Protocol: [frozen design](../../docs/recurrent-register-memory-proving-ground.md). Registration commit 6181d310bc1d79717f05ec47aa72a3cff23d8b08; implementation freeze 2e6abf2cd47fe642440e950dd5a10b0389030152.

| Length | Arm | Exact vectors / 384 | Correct bits / 3072 | Median warm batch ms |
|---:|---|---:|---:|---:|
| 16 | exact | 384 (100.00%) | 3072 (100.00%) | 0.0535 |
| 16 | window16 | 384 (100.00%) | 3072 (100.00%) | 0.0540 |
| 16 | rnn8 | 45 (11.72%) | 2315 (75.36%) | 0.1204 |
| 16 | rnn32 | 334 (86.98%) | 3020 (98.31%) | 0.3099 |
| 16 | reset8 | 31 (8.07%) | 2239 (72.88%) | 0.1223 |
| 16 | reset32 | 144 (37.50%) | 2724 (88.67%) | 0.2947 |
| 64 | exact | 384 (100.00%) | 3072 (100.00%) | 0.2132 |
| 64 | window16 | 228 (59.38%) | 2892 (94.14%) | 0.0542 |
| 64 | rnn8 | 23 (5.99%) | 2185 (71.13%) | 0.4984 |
| 64 | rnn32 | 295 (76.82%) | 2971 (96.71%) | 1.1883 |
| 64 | reset8 | 22 (5.73%) | 2177 (70.87%) | 0.5025 |
| 64 | reset32 | 287 (74.74%) | 2958 (96.29%) | 1.2080 |
| 256 | exact | 384 (100.00%) | 3072 (100.00%) | 0.9313 |
| 256 | window16 | 230 (59.90%) | 2886 (93.95%) | 0.0551 |
| 256 | rnn8 | 14 (3.65%) | 2173 (70.74%) | 2.1704 |
| 256 | rnn32 | 288 (75.00%) | 2964 (96.48%) | 5.1839 |
| 256 | reset8 | 14 (3.65%) | 2173 (70.74%) | 2.1003 |
| 256 | reset32 | 288 (75.00%) | 2964 (96.48%) | 4.6540 |

Width8 has 2,176 parameter bytes + 64 bytes state; width32 has 14,656 parameter bytes + 256 bytes state. Exact registers use 8 bytes; storing the 16-event replay window takes 16 uint8 event bytes (plus any pointer; no parameters). Exact/window candidate computes a batch from event history, not streaming network latency. Timing is median across the three seed-level medians (five warm forward passes), training is included in total candidate cost, training elapsed per seed and arm in summary. Reset starts from zero at midpoint on same sequence. Training had equal 600 batches and stream but unequal matrix operations/parameter counts.

Candidate 3.875s, audit 0.624s including corruption controls, independent deterministic rerun 3.843s; cumulative child peak RSS 30340 KiB. Exact receipt SHA256 `80eb3fd92541b4d419af73f9220565ed8204338ddf0519f01f11cfbbf49b1a1c`. Independent reverse last-write truth and alternate einsum recurrence checked 6,912 vectors / 55,296 bits, rejected five tamper controls; byte-identical repeat. This does not independently verify training optimization.

## Reproduce

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python tools/recurrent_register.py /tmp/x97.json /tmp/x97-timing.json
python tools/recurrent_register_audit.py /tmp/x97.json
base64 -d runs/X97-dev-001/receipt.gz.b64 | gzip -d > /tmp/x97-archived.json
sha256sum /tmp/x97-archived.json /tmp/x97.json
```

## Limits and next decision

Authored eight binary register task with exact supplied event semantics and dense uniform overwrites; longer streams are not necessarily long retention, since only most recent write matters. Train uses dense all-register labels at every step, three seeds, two widths, one optimizer, one event family; no RMT/Coconut reproduction, external validity, or learned reasoning guarantee. Reset is a diagnostic, not proof of interpretable memory. No independent optimizer or gradient verification; independent inference and oracle checks only. Array storage omits runtime, allocation and input buffers; timing excludes deployment/human review. Window replay assumes last 16 events available. No power measurement. Next: preregister a fresh sparse-write retention stress test where a subset of registers is written once early and queried after many irrelevant events, comparing a gated recurrent model against explicit storage. Do not tune against X97's outcomes or claim general memory.
