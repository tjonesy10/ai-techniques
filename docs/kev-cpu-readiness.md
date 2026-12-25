# Kev-0.8B CPU readiness (not a model quality experiment)

Use only published CPU wheels, pinned source, independently hash-verified weights, local-only loading, and `torch.load(weights_only=True)`. Source model.py inspected for relevant loading, encoding, pointer scoring and external side effects; the smoke does not launch a server or use an API key. No remote checkpoint Python execution. No training. CPU 4 threads, FP32, bounded two short requests. Pass only if hash and package checks pass and both distributions are finite, normalized and correct size. Selection correctness is logged but not an efficacy endpoint.

[Manifest](kev-cpu-readiness-manifest.json) pins complete Hub revisions, release digest, LFS and Git blob hashes. GitHub archive should be checked before extracting only explicit regular members (adapter_config.json, adapter_model.safetensors, head.pt); no extraction of arbitrary tar paths. Download base files into local disk, not RAM-backed tmpfs. Do not reuse partial files without full digest verification.

Pinned source: obtain kev/model.py and empty kev/__init__.py at specified commit. Do not execute unreviewed code. Set up isolated target directory for PyTorch 2.8.0+cpu via official CPU wheel index and dependencies listed in [requirements](../tools/kev_extra_requirements.txt) (hash-checked wheels; no dependency resolver reinstall). Use Python 3.12, standard installed numpy and other existing platform libraries; record exact environment. With artifacts available, run:

```sh
PYTHONPATH=/tmp/kev-runtime:/tmp/kev-src HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 timeout 120s python3 tools/kev_cpu_smoke.py --manifest docs/kev-cpu-readiness-manifest.json --base /path/to/verified/base --adapter /path/to/verified/adapter --source /tmp/kev-src
```

If timeout or runtime error, log exact failure; continue an independent research track rather than retrying blindly. A readiness pass does not establish routing, accuracy, calibration, speed advantage, or power. First evaluation must be separately frozen and compare simpler alternatives on fresh tasks unrelated to named training corpora.

## Verified result

Readiness passed on 2026-12-25 UTC. See [run](../runs/kev-readiness-001/README.md). Use [asset preparation](../tools/prepare_kev_assets.py) with a local disk root (base weights about 1.75 GB), followed by the smoke using root/base, root/adapter and root/source. This is a readiness result, not an evaluation.
