# Shared small-model lab: X271
Keep one research repo and one shared fixture/runner; do not create model forks or duplicate heavyweight weights. Model configurations pin both weights and compatible runtime, with runtime-specific switches confined to the backend. Use the same text tasks, exact validator and budget for every backend. Store prompts, results, configuration, receipts and negative findings; keep weight files out of Git. Later add held-out datasets, retrieval and structured state, verifier-guided search, routing and actual tool use through this interface.

## Frozen first diagnostic
Twelve manually constructed development questions, four each arithmetic, state tracking and logical implication/ordering, no claim of secret held-out generalization. Both use the same raw four-option completion template, not model-specific chat templates, and a one-next-token budget. Compare direct versus an unrelated worked example targeted by known task category (not learned retrieval); alternated arm order per question. From exactly the same logits compare raw greedy label with restricted A-D selection (maximum logit across exact single-token letter/space-letter variants; fail if any letter missing); tie by lexical order. No further generation, no added context reordering after outcomes. Test Dory IQ Q4_K_M one and four loops, Inkling IQ1_S original three passes, CPU six threads, independent 512 context per question, one model load per configuration. Use no vision, network inference, power estimate or paid compute. This intentionally isolates next-token selection and prompt conditioning; not a free-form reasoning benchmark. The models differ in weights, quantization and architecture, so cross-model differences are descriptive, not causal loop/architecture effects.

Primary: exact correct answers out of 12 for each arm/backend/decoding rule; report invalid raw labels, missing/error as failures. Per-case prompt token count, wall and process CPU (including new context construction), plus one complete load/process receipt and peak RSS. Shared prefill cost for both decoding rules, not two separate runs. Report per-arm CPU per correct with shared startup reported separately; no pretend equal context length or comparable full-system power. Independent frozen worked answer key, exact decoding, invalid label controls. For an arm to indicate improvement in this tiny fixture require at least two additional exact correct, no lost previously correct cases, and nonincreasing per-case CPU-seconds per correct vs its matched baseline; zero-correct ratios undefined. For constrained vs raw require at least one extra correct and no lost raw correct at identical model-forward budget (not claiming equal total CPU cost). For Dory4 vs Dory1 compare direct unconstrained and example constrained separately; same two-extra/no-regression/CPU-per-correct gates. Keep negative/null and incomplete results; this is development evidence only and no promotion without larger independent held-out evaluation. 600-second timeout per configuration; no retries or tuning after observing outcomes.

Reproduce: build pinned CPUs per respective smoke docs; run `python tools/x271_model_probe.py --workspace /path/to/models --output /tmp/x271 --backend dory1` then dory4 and inkling3; run `python tools/x271_model_probe_audit.py /tmp/x271`. Weight file paths and exact hashes are in the runner. 

## Disposable workspace recovery

The cloud workspace can be reset between sessions, including downloaded GGUFs
and compiled runtimes. The repository and all published experiment receipts
remain the source of truth. Recreate only the needed backend from pinned
revisions, without any paid compute:

```sh
python -m tools.rehydrate_cpu_models --workspace /path/to/models --backend both --plan
python -m tools.rehydrate_cpu_models --workspace /path/to/models --backend inkling
# Or --backend dory, or --backend both if disk space allows.
```

The first command prints exact inputs without downloading or making changes.
The second installs pinned build tools in the specified workspace, verifies
model bytes and SHA-256, fetches the reviewed CPU runtime at its pinned revision,
refuses mismatched/modified tracked checkouts, and builds the shared libraries.
A conservative storage preflight checks free bytes before dependencies or downloads, including remaining bytes of partial files and 512 MiB of build headroom. It does not guarantee total build storage or RAM sufficiency. Check the actual selected writable filesystem with `df -h`: X663 restored the 7.76 GB Inkling checkpoint on a workspace volume with 19 GiB available, despite a separate /tmp filesystem with only 4.7 GiB available.

Downloads may resume from a partial file; a mismatched full file is not
silently reused or overwritten. Expected model disk space is 2.76 GB for Dory
and 7.76 GB for Inkling, plus build files and partial download overhead. No
weights or dataset source text are committed. Record preparation costs separately
from measured inference, especially after a cold restart. This script does not
run model inference, pay for compute, or promise workspace persistence.
