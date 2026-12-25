# X43: base-model-compatible prompt restores useful loop-depth behavior

Protocol frozen at f617b047a76b1fc16f29219c9a1fef5285dbfada.
12 fresh authored expressions, 144 paired uncached CPU BF16 forwards.
Exact AST 12/12; majority digit 2/12; copying first operand 0/12.
Every logged receipt validated, all five deliberate corruption controls
rejected. No paid calls or power measurements.

| Model/format | 1 pass correct / s | 2 passes correct / s | 3 passes correct / s |
|---|---:|---:|---:|
| ARLoop bare | 1 / 1.375 | 1 / 2.737 | 3 / 4.591 |
| ARLoop 3 demos | 0 / 2.764 | 3 / 6.083 | 10 / 8.622 |
| PreNorm bare | 0 / 1.211 | 1 / 2.306 | 1 / 3.389 |
| PreNorm 3 demos | 1 / 2.397 | 1 / 4.747 | 6 / 7.368 |

Both trained-depth few-shot models now beat majority and copying. The
global top token is also the exact digit for all 10 (ARLoop) and 6
(PreNorm) correct cases. ARLoop at three passes has 7 additional correct
with no regressions relative to its own bare format and two-pass few
shot; the analogous PreNorm comparison gains six and loses one.
These paired counts are a supplemental descriptive audit. ARLoop
few-shot depth three solves 4/4 simple, 4/4 precedence, 2/4 nested;
PreNorm 4/4, 2/4, 0/4. Thus depth and examples matter on this fixture,
but the exact solver still wins.

Time per independently correct digit (including failed calls) at
trained depth: ARLoop few-shot 0.862 s vs bare 1.530; PreNorm few-shot
1.228 vs bare 3.389. ARLoop 0.862 vs PreNorm 1.228 is ~29.8% lower
descriptively, despite higher total forward time (8.622 vs 7.368s).
The few-shot prompt uses 402 input tokens per arm vs 114 bare, so
not matched FLOPs across formats. ARLoop and PreNorm share tokenizer,
given prompts and pass counts; CPU implementation wall time differs.
Cold load ~0.56/0.57s, peak RSS ~3.62 GiB each. No measured energy or
dollars per accepted task; local inference had no added API bill.

X42's bad result was prompt/task dependent: X43 changes **both** input
family and format. Within X43, matched bare vs few-shot shows useful
examples; no direct causal comparison of X42 and X43 formats on same
tasks. Small correlated authored tasks, single-digit forced-choice and
one timing measurement per case; no broad generalization or model
architecture verdict. Use structured exact arithmetic when available.
Do not tune repeatedly on this family; move to distinct real tasks
with acceptable quality thresholds, independent verification and
resource accounting. Later test held-out prompt transfer and compare
adaptive compute against fixed trained depth.

Reproduce using the same pinned runtime and asset preparation as X42:
```sh
for m in ARLoop-0.6B PreNormLoop-0.6B; do
  PYTHONPATH=/tmp/arloop-extra:/tmp/arloop-runtime HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 \
    python3 benchmarks/arloop_completion/evaluate.py --manifest docs/arloop-checkpoint-manifest.json --root /path/to/models --model "$m" --out /tmp/x43-new
done
python3 benchmarks/arloop_completion/verify.py /tmp/x43-new
```
