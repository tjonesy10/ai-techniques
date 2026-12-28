# X447: external conversational arithmetic intent routing

**Three of six gates passed. The small model adds no value to this narrow task; the compact current-question specialist is the strongest candidate.** On an independent held-out cohort from the public ConvFinQA development split (12 subtract, 12 divide; distinct reports from training and each other; no normalized current-question exact repeat in eligible train), the model chose the second label on every prefill, even when labels were reversed. This measures intent approximation, not the full annotated program or actual execution.

| Proposal | Correct /24 | Wrong | Hold |
|---|---:|---:|---:|
| Lexical | 13 | 5 | 6 |
| Specialist current question | 24 | 0 | 0 |
| Specialist recent questions | 19 | 5 | 0 |
| Dory current only | 12 | 12 | 0 |
| Dory recent questions | 12 | 12 | 0 |
| Dory reversed labels with context | 12 | 12 | 0 |
| Dory context-order agreement | 0 | 0 | 24 |
| Dory + contextual specialist agreement | 9 | 2 | 13 |
| Lexical + contextual specialist agreement | 9 | 0 | 15 |

4346 eligible training turns from 3037 dialogues; 421 development dialogues, 119 and 281 eligible subtract/divide turns pre distinct-document quota. Selection is label-balanced and one per report, so not representative of deployment prevalence. 78 actual CPU prefills including six repeats; 5427 input tokens. Only 36/78 greedy tokens were valid A/B, all B. Restricted decoding forced B in all three primary arms. No text model competence claim from these scores; label order sensitivity is a failure, not uncertainty calibration. Current-only specialist has no observed errors on this tiny cohort, but zero observed is not proof of zero risk. Extra history can hurt even when exact original memory is preserved. Neither agreement nor typed arithmetic verification establishes intent.

Measured current specialist fit 0.3785 CPU s, inference 0.0044; context fit 1.0393 s, inference 0.0092. Dory current 103.708 CPU s, context 168.030, reversed 167.892, six repeats 42.715, load 2.235. Context CPU/correct including load 257.1x contextual specialist fit+infer. All execution 91.816 elapsed, 6.750 parent CPU s and 486.433 child CPU s; peak parent 295684 KiB, child 3319856 KiB, separate process peaks, not total concurrent RAM. Costs exclude download/build; no power measurement.

Frozen input hashes, report and question disjointness, independent last-op parser, SQL recount, three altered reference/authority receipts and two repeated specialist fits plus six model repeats all pass. Context gain, model exceeds specialist and cost gates fail. No authority assigned, no real financial computation or publication. Source derives from FinQA (earlier lab experiments used that source); selected slice does not establish domain-independent transfer or lack of pretraining contamination. Keep the parser/specialist-first architecture and test an unseen source with more than two supported operations, genuinely ambiguous turns, and independently defined confirmation before settlement. Do not tune this frozen cohort.

## Reproduction

[Protocol](../../docs/persistent-worker-convfinqa-intent.md), [source archive](https://github.com/czyssrs/ConvFinQA/tree/cf3eed2d5984960bf06bb8145bcea5e80b0222a6), [Dory weights](https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/tree/82f9f792d1194b9a57a201416a5fd491e70b924f), [runtime](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521). Build the same X443 one-token probe following [X443](../X443-heldout-001/README.md), then:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python3 tools/x447_convfinqa_intent.py /tmp/convfinqa/data.zip /tmp/model/dory.gguf /tmp/doryprobe /tmp/x447-result
python3 -m unittest discover -s tests -p 'test_x447*'
```

[Metrics](metrics.json), [receipts](receipts.json), [preregistration](preregistration.json). Receipt digest includes timing (not claimed bit-exact for full receipts); six repeated model choices and specialist predictions match. Source report and dialogue text remain local.

Publication checks: corpus 3,783 records; preregistration, resources (55 pinned HF entries), regenerated findings/frontier/site, Markdown links and git diff check pass. Full local unit suite: 434 tests run, 433 passed, one skipped; targeted three tests passed.
