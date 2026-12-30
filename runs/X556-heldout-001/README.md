# X556 — a compact intent proposer clears competence, not adoption

Frozen [protocol](../../docs/compact-intent-qualification-protocol.md)
published at `fa9e12ee16718bdcdf6b7109aea34b4bb42e5963` before downloading
the scored validation files. The source is public SNIPS CC0 data; 140
distinct training and 280 distinct validation utterances across seven
intents, with cross-split/cross-label normalized duplicates excluded.
The exact model/tokenizer/config and 15 source blobs matched their pins.
No slot labels, examples or user authority were supplied as model inputs.
This is a public split, not a secret or contamination-proof test.

Two actual CPU ONNX executions of the frozen 87,377,068-byte DeBERTa
NLI checkpoint, 2,940 paired forwards each, batch32/4 threads. Each
candidate is a separate NLI hypothesis. The calibrated readout adds
seven scalar offsets selected with 140 training labels; it edits no
weights. The char TF-IDF/logistic baseline uses those same 140 labels.

| Arm | Top 1 | Top 2 | True-vs-other pairwise AUC |
|---|---:|---:|---:|
| Native NLI (zero shot) | 241/280 (86.07%) | 255/280 | .95238 |
| Additive class offsets | 235/280 (83.93%) | 258/280 | .94464 |
| Character lexical classifier | 271/280 (96.79%) | 278/280 | .99345 |

Native model passes the 80% competence floor. Calibration reduces
top-one by six and pairwise ranking by .00774; movie-screening recall
drops 31/40 to 22/40. It improves top-two by three but misses the
quality gate. Learned lexical routing makes only nine mistakes and is
the current default. The task is a fixed seven-intent closed catalog:
neither approach establishes correct intent for novel or ambiguous
requests. A guessed intent is not authorization for an action.

| Replay | Native complete attributed CPU/correct | Calibrated CPU/correct | Lexical fit+score+admission CPU/correct | Peak combined RSS |
|---|---:|---:|---:|---:|
| A | .5780 s | .5932 s | .002061 s | 690,704 KiB |
| B | .6070 s | .6231 s | .001211 s | 625,712 KiB |

Both neural arms are charged source/model admission, load and all
2,940 pairs (including the 140 labeled calibration texts, unnecessary
for native-only deployment); calibrated also pays offset fitting.
Lexical is conservatively charged the same admission interval which
includes the model hash and would not be needed in a lexical-only
run. No standalone lexical peak memory measurement; combined RSS
includes both models. Even this favorable cost boundary leaves
calibrated ~288–515x more CPU per correct proposal. Shell time
41.503/39.742 s wall, 143.904/148.310 s user+sys. Independent audit
and downloads outside inference timing; record acquisition separately
from per-batch work, don't infer power.

Six integrity gates pass: source/checkpoint pins, disjoint exact sample,
complete finite outputs, exact repetition (maximum logit delta zero),
independent source/rank metric recount and all 10,080 wrong-first-label
receipt mutants rejected. Reversed serialized candidate order restored
by identity; this is score verification, not a separate model forward
under reordered text (pairs are independent). The audit does not
verify model internals or prove semantic correctness of a high score.
All three preregistered adoption conditions fail. No weight edit,
autonomous action, broader reasoning or power result.

## Reproduce

Retrieve pinned files named in the protocol using GitHub raw paths
at the stated revision (including LICENSE), and the model/tokenizer/config
from the pinned Hugging Face revision. Store under a local asset root
with original source paths, model file at root. Do not execute upstream
code. Install pinned repository requirements; run:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x556_intent.py ASSET_ROOT a.json
python3 tools/x556_intent.py ASSET_ROOT b.json
python3 tools/audit_x556.py ASSET_ROOT a.json b.json
python3 -m unittest discover -s tests -p test_x556_intent.py -v
```

Exact original receipts compressed using gzip -n; verify decompressed
bytes against receipt.sha256. Outputs reproduce the raw public CC0
utterances, source index and scores. Implementation digests and actual
run time bounds included. The next bounded falsification is a **new**
source-disjoint remainder cohort with cheap lexical routing first and
NLI only under a frozen lexical uncertainty rule. Measure actual
recovery, false switches, out-of-catalog holds, full cost and
independent grounding, rather than tuning the nine scored errors.
Before weight-space surgery, require residual errors that cheap
calibration or an exact specialist cannot solve.

Full regression after adding the four targeted checks: 657 tests,
656 passed and one skipped. Corpus 4,660 records, 61 registry pins,
preregistration, derived findings/frontier/site, Markdown links and
git diff whitespace checks all passed.
