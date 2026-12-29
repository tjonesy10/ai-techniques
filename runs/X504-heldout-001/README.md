# X504: base competence fails before weight surgery

**Stopped by the preregistered competence gate; no pretrained weight interventions applied.** [Frozen protocol](../../docs/weight-space-specialist-sufficiency-protocol.md), [preregistration](preregistration.json), locally frozen commit 9dace7d before model run, published as cae4f6a5df11c0b315ea39f2aecdfce0a8b85bad before result publication (not before measurement). This is a small-model controlled diagnostic, not a reproduction of the user-supplied Double Dissociation results or a looped model.

Actual pinned SmolLM2-135M-Instruct, 134,515,008 parameters, safetensors SHA256 matched, standard Llama float32 CPU, Torch 2.7.1+cpu and Transformers 4.53.3. The restricted candidate projection agrees with the official full-vocabulary forward within 4.77e-6 on two control prompts. Direct continuation logits, not free-form generation. Source fact test contains 48 different independent-country groups selected from pinned ODbL countries.json, and math 48 distinct operand pairs. The full model's predictions:

| Subtask | Development | Held-out clean |
| --- | ---: | ---: |
| Capital (four one-token options) | 16/16 | 24/24 |
| Region (four options) | 12/16 | 18/24 |
| Addition (ten one-digit options) | 0/16 | 4/24 |
| Subtraction (ten one-digit options) | 3/16 | 3/24 |
| Fact combined | 28/32 | 42/48 |
| Math combined | 3/32 | 7/48 |

The math score misses the required 29/48. Paired unrelated-clause controls: factual 9/12, math 5/12 (not independent additional groups). Do not compare across differently sized answer sets as direct evidence of separation; direct completion is a poor elicitator of math in this checkpoint and task. The result does not show that math circuits are absent or that larger models cannot solve these problems. No lesion/keep-only or speed comparison ran, so necessity, sufficiency and efficiency are **unevaluated**, not negative ablation results.

Development-only (no held-out labels) activation masks were constructed before held-out scoring. Each targeted and random set is 384/1536 channels per layer, matching counts in eight down-projection norm bins. Random/target selected column Frobenius norm ratios: math .99450–1.00169, fact .99537–1.00350. These are frozen candidate interventions only; no claim of functional specificity. Original model digest unchanged and repeated 120 logits/predictions and mask IDs exactly. Independent source/tokenizer arithmetic/country answer recount verified all 120 predictions, rejected 480 altered receipts. Model load 1.436 CPU s, dev profiling/mask construction 5.350 CPU s, full mixed held-out ranking 14.188 CPU s; process peak 1,209,900 KiB, no implied energy. [Results](results.json), [candidate masks](mask-freeze.json.gz), [verification](verification.json), [repeat](repeat.json).

The next useful work is a **competent-model admission test** on fresh arithmetic rather than applying selective edits to a model already at only 7/48 arithmetic accuracy. Use a stronger pinned small model or a frozen independently defined instruction format on a *new* cohort; do not tune or reuse these held-out items. Then compare necessity against matched random controls and physically narrow channels for sufficiency. Keep exact arithmetic and factual retrieval as cheaper baselines. A separate synthetic tensor test checks the narrow-SwiGLU implementation, not its effect on the pretrained model.

## Reproduce
Acquire the four checksum-pinned local model assets from [X106 asset manifest](../X106-dev-001/assets.json) and countries.json from [pinned source](https://github.com/mledoze/countries/tree/9e13b8122d6cff388ad8419ca546e91e8ebc6aaf). No source code from this repo executed. Source database not redistributed, and predictions contain only hashed IDs and token results.
```sh
python tools/x504_cases.py /tmp/countries-x504/countries.json /tmp/x504-model/tokenizer.json /tmp/x504-cases.json
OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1 python tools/x504_weight_specialists.py /tmp/x504-model /tmp/x504-cases.json /tmp/x504-run
python tools/x504_verify.py /tmp/x504-cases.json /tmp/x504-run/results.json /tmp/countries-x504/countries.json /tmp/x504-model/tokenizer.json /tmp/x504-run/verification.json
python -m unittest discover -s tests -p test_x504_weight_specialists.py -v
```

Synthetic compact-SwiGLU equivalence unit test passed with optional Torch runtime. Full regression initially ran during dependency installation and had five missing-dependency import errors; after pinned binary wheels completed in isolated temporary storage, all **524 tests passed** in 14.355s including the optional tensor test. Corpus (4,414 records), preregistration, resources (61 pinned datasets), regenerated artifacts, and Markdown links passed.
