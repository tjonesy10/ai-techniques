# X42: matched loop-depth arithmetic diagnostic

Protocol registered at 01f80ed4d31402ac7dbe4ff51f5a95f7c0645f0e.
Both publisher checkpoints rehydrated and all manifest files verified.
192 real offline CPU BF16 uncached forwards, four threads, 16 expression
pairs, 2 renderings, 3 depths, 2 models. The independent AST parser
confirmed identical operator trees and all gold labels; all 192 receipts
validated, all five corruptions rejected.

## Primary results

All 12 arms have 16 cases each. Parentheses made no difference to
restricted digit accuracy for either model.

| Model/render | Depth 1 correct / s | Depth 2 correct / s | Depth 3 correct / s |
|---|---:|---:|---:|
| ARLoop/raw | 5 / 2.407 | 5 / 4.653 | 1 / 6.852 |
| ARLoop/structured | 5 / 2.559 | 5 / 4.744 | 1 / 7.145 |
| PreNorm/raw | 5 / 1.790 | 5 / 3.458 | 1 / 5.082 |
| PreNorm/structured | 5 / 1.795 | 5 / 3.436 | 1 / 5.202 |

The exact AST baseline is 16/16. Constant 1 is 5/16. At each 1→3
comparison, one case improves and five regress. The global top-token
correctness is 0 or 1 of 16 in each arm. Raw prompts total 247 tokens per
arm, structured 255. Cold loads ~0.632s/0.601s, peak RSS 3,794,116 /
3,791,456 KiB; no measured energy or total dollar cost. In raw ARLoop
seconds per correct choice worsens from 0.481 to 6.852, and for PreNorm
from 0.358 to 5.082. Even the fastest arm does not beat constant guess.

## Post-hoc diagnostic (not preregistered)

Every one- and two-pass restricted prediction is the digit 1 (128
calls). Every three-pass restricted prediction copies the expression's
first operand (64 calls). The two models agree on all 96 paired
restricted predictions but **no** paired probability arrays are exactly
identical. Both learned a non-solving behavior under this specific
answer format; depth changes the shortcut rather than computing the
expression. Structural parentheses did not fix it.

These models are base (not instruction-tuned), the question template
may not match their pretraining, and a digit-restricted next-token
probe is not a full generative evaluation. Do not conclude ARLoop or
other recurrent systems cannot do arithmetic from this small authored
slice. Use exact algorithms for known arithmetic; test a more natural
base-model completion prompt on a separately frozen new family before
generalizing. Further inference on these identical cases is not useful.

Resource boundary: checkpoint downloads had to be repeated because the
computer was reset between turns (4.66 GB stored weight payload).
Runtime initialization and rehydration separate from model forward
timing; no local API bill, but no zero total cost claim. All raw model
receipts, protocol and runtime metadata retained; no generated code or
actions executed.

Reproduce as in readiness docs, with:
```sh
for m in ARLoop-0.6B PreNormLoop-0.6B; do
  PYTHONPATH=/tmp/arloop-extra:/tmp/arloop-runtime HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 \
    python3 benchmarks/arloop_arithmetic/evaluate.py --manifest docs/arloop-checkpoint-manifest.json --root /path/to/models --model "$m" --out /tmp/x42-new
done
python3 benchmarks/arloop_arithmetic/verify.py /tmp/x42-new
```
