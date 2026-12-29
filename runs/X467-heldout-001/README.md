# X467: Learned recurrent text-to-binding proposals

[Registered protocol](../../docs/wsp-learned-binding-protocol.md) · [training and evaluation](../../tools/x467_wsp_learned_binding.py) · [independent relational audit](../../tools/audit_x467_wsp_learned_binding.py)

**Three of six frozen gates passed. Do not adopt the learned parser.** A 2,019-parameter recurrent network learned every training clause (1,800/1,800). The measured complete-rule accuracy on new aliases and familiar clause forms was excellent, but transfer and abstention failed.

| Held-out cohort | Bag classifier | Strict known grammar | Recurrent | Hand-authored directional cues |
|---|---:|---:|---:|---:|
| Known forms, 64 | 28 | 33 | 64 | 64 |
| Recombined forms, 64 | 6 | 0 | 42 | 64 |
| Novel syntax/words, 64 | 2 | 0 | 4 | 64 |
| Invalid rules correctly held, 64 | 47 | 64 | 14 | 64 |

For the first three rows, count only exact complete ASTs with identical independent closure. The recurrent model accepted 110/192 valid rules by the reference criterion, compared with 36/192 for bag, 33/192 strict, and 192/192 cues. Recurrent clause accuracy was 192/192 known, 168/192 recombined, 94/192 novel, 72/192 on invalid rule clauses. The remaining 132 recurrent proposals were wrong **but executable**, including 50/64 invalid rules; 10 of these errors on valid rules happened to produce identical full traces on the sampled relations. A matching trace does not establish source semantics. The independently authored cue baseline knows directional vocabulary including novel forms and listed invalid operators, so its perfect fixture result is **not** evidence of robust general parsing or learned transfer.

Training of both models took 2.310 CPU seconds; 8,076 recurrent coefficient bytes (float32), bag 672 coefficient bytes (float64), excluding vocabulary, code, framework and training data. Normalization .00175 CPU s, encoding .01444 s shared by models. Prediction plus compile/closure: recurrent .07027 s, bag .05785 s, strict .00747 s, cue .02520 s. Including applicable normalization/encoding, recurrent inference per accepted valid rule is about .000786 CPU s versus cues .000140 s (~5.6x), before training. These are measured batch-script component costs, not standalone service benchmarks. The whole primary took 2.576 CPU seconds, RSS 151,188 KiB; independent audit .108 seconds. All 256 cases, 1,024 candidate traces (including holds), 260 wrong executable proposals across all arms, and 18 wrong same-trace proposals independently checked. Two corruptions rejected; deterministic receipt replay was byte-identical.

The learned order-sensitive recurrent model beats bag on this fixture, but does not yet beat inexpensive authored cues. Exact symbolic identities were supplied by explicit markers; the network predicts only orientation/unsupported. No claims about arbitrary language, transformers, training-free model editing or general intelligence. Next: use a disjoint externally authored compositional textual-rule task to test parsing from unmarked language, or a stronger learned candidate with independent abstention/verification. Do not retune against this cohort.

Reproduce:
```sh
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x467_wsp_learned_binding.py /tmp/x467
python3 tools/audit_x467_wsp_learned_binding.py /tmp/x467
python3 tools/x467_wsp_learned_binding.py /tmp/x467-repeat
cmp /tmp/x467/receipts.json.gz /tmp/x467-repeat/receipts.json.gz
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```
