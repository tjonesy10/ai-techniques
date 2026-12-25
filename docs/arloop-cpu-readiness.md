# Paired ARLoop / PreNormLoop CPU readiness

This is an acquisition and execution check, not a quality benchmark.
Register before running model inference. Two publisher checkpoints in
[manifest](arloop-checkpoint-manifest.json), one model process at a time,
CPU only, BF16 activations and weights, PyTorch 2.8.0+cpu, transformers
5.22.0, safetensors 0.8.0, accelerate 1.15.0. Use local offline reviewed
Python modules only after verifying all manifest source and weight hashes.
Initial dependency resolution showed transformers 5.22.0 requires safetensors >=0.8.0, so pinned 0.8.0 before inference. If dependencies cannot be installed, preserve the exact blocker; do not
substitute a model or modify a checkpoint silently.

Fixed input "The capital of France is", identical tokenization. Run one
uncached forward at trained 3 passes, then early exits 1/2 using same
loaded tensors. Check finite 49152-element last logits. Reset to three
passes, compare full uncached logits against prefix+last token cached
inference (fresh cache). Pass condition: all finite and same argmax,
maximum absolute difference <=0.25, mean <=0.03. This tolerance is a
smoke criterion, not bit equality or broad cache validation. Record cold
load, three forward times, cache comparison time, input length, output
top token and process peak RSS. Report any failure as observed; no
accuracy benchmark or wall energy claim. Direct paid inference: none.
Total setup budget 240 seconds for asset fetch, 120 seconds per dependency
install, 120 seconds per model smoke. Stop if no CPU support or hash mismatch.

```sh
python3 tools/prepare_arloop_assets.py --manifest docs/arloop-checkpoint-manifest.json --root /path/to/models
PYTHONPATH=/path/to/verified-runtime HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 \
python3 tools/arloop_cpu_smoke.py --manifest docs/arloop-checkpoint-manifest.json --root /path/to/models --model ARLoop-0.6B
# Repeat in a fresh process for PreNormLoop-0.6B.
```

Readiness is a prerequisite for the future separately registered comparison
under Q02, Q04, Q13, Q14. No source-published benchmark replicated.

## Runtime installation

Install the CPU torch wheel separately, then the resolved hash-pinned requirements (Python 3.12 Linux x86_64). No source distributions.

```sh
python3 -m pip install --only-binary=:all: --target /tmp/arloop-runtime --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple 'torch==2.8.0+cpu'
python3 -m pip install --no-deps --only-binary=:all: --require-hashes --target /tmp/arloop-extra -r tools/arloop_extra_requirements.txt
export PYTHONPATH=/tmp/arloop-extra:/tmp/arloop-runtime
```

[Readiness outcome](../runs/arloop-readiness-001/README.md): ARLoop passed, PreNorm cache threshold failed; both uncached execution paths ready for bounded quality tests.
