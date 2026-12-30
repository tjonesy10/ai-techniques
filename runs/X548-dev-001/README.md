# X548: compact dialogue reader, bounded versus full source

[Preregistered protocol](../../docs/compact-dialogue-reader.md);
freeze commit `1dbcdc0e6824e8fbf02a29d28e9597f4abdef3c6`.
[Machine-readable result](result.json).

## Outcome

Actual int8 tinyRoBERTa ONNX CPU inference on 96 later questions from
48 QuAC train titles, disjoint from 144 prior X546/X547 titles; 86 positive,
10 no-answer. Prior whole-file annotation screening and unknown model
pretraining contamination preclude a pristine heldout claim. No training,
no historical gold text, no tuning. All six integrity gates pass; adoption
fails decisively.

| Arm | Correct source span present in one forward (of 86) | Exact candidates | Correct native proposals | Wrong native proposals | Holds | Forward CPU s incl. selection | Input tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | 86 | 3 | 2 | 40 | 54 | 96.049 | 41,613 |
| Top one | 35 | 2 | 1 | 56 | 39 | 10.468 | 9,077 |
| Top three | 55 | 3 | 2 | 66 | 28 | 29.353 | 27,244 |

Wrong proposals include 4/6/7 no-answer cases respectively. Exact coordinate
matching is stricter than normalized span EM or token F1; this test is not
the official QuAC metric. Full access to evidence does not yield accurate
span selection. Bounded reading reduces CPU drastically but selects even
fewer correct answers, issues extra incorrect proposals, and fails the
registered quality gates. Cross-window max margin is especially unreliable.
No model proposal establishes semantic authority or permission.

Both replays audited all 480 actual forwards via independent end-index
enumeration of logits and offsets, and candidate/hold digests and logit
digests are identical. Forward/reverse CPU 214.65/210.41s, wall
171.76/167.85s, including independent enumeration and temporary trace writes.
Shared setup 3.35 CPU seconds, weight artifact 82,141,214 bytes,
process peak RSS 378,464 KiB. Per-arm CPU includes ranking, encoding,
inference and selection; independent audit cost is in whole replay only.
Raw intermediate logits were retained temporarily for checks, not published;
the output contains the replay digests and counts. No measured watts.

Reproduce from repository root with pinned files listed in protocol/X347:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false \
  timeout 420 python3 -m tools.x548_compact_dialogue_reader \
  /tmp/x548-quac.json /tmp/x548-model runs/X548-dev-001/result.json
```

Sources: [QuAC author dataset](https://s3.amazonaws.com/my89public/quac/train_v0.2.json),
[reader model commit](https://huggingface.co/onnx-community/tinyroberta-squad2-ONNX/tree/7c9f69b7e6228375169a4553bcfa6639152e3a69).

Next: stop repeating small-reader rank heuristics. Distinguish dialogue
reference resolution and exact coordinate selection using a new source
with explicit independently labeled referent binding. Use an actual
competent model only after a disjoint baseline qualification; otherwise
ask a targeted clarification and hold the semantic contract. Do not
mistake a reader's large margin or exact substring for correctness.

Validation: all ledger, derived, link and whitespace checks passed; 630 tests (629 passed, one skipped).
