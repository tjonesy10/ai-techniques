# X78: speculative decoding versus greedy decode on a pinned local pair

This protocol is frozen before any speculative or greedy held-out generation for X78.

## Question

Can a cheaper Q4_K_M draft of the same pinned Qwen2.5-0.5B-Instruct checkpoint reduce CPU wall time versus FP16 greedy decoding while emitting the same greedy tokens?

A speedup without matched outputs is not a win. CPU draft/verify overhead may erase any gain.

## Pinned artifacts

Same model revision, hashes and llama.cpp runtime as [X79](quantization-cpu-proving-ground.md). Target is FP16. Draft is Q4_K_M. `--spec-type draft-simple --spec-draft-n-max 4`. Temperature 0, greedy.

## Splits

- Development: four prompts taken from WikiText-2 raw validation, used only to confirm the binary accepts the draft flags.
- Held-out: eight prompts taken from WikiText-2 raw test, frozen as SHA-256 of the prompt file before generation. 48 new tokens per prompt.

Prompts are the first non-empty validation/test paragraphs of at least 80 characters, truncated to 240 characters. The held-out prompt file hash is recorded before the timed comparison.

## Metrics

Primary: exact token-string identity with FP16 greedy output on every held-out prompt.

Secondary: median elapsed seconds over the eight held-out prompts, three repetitions, order rotated. Draft acceptance is recorded when the runtime prints it.

Energy: wall joules `null`. RAPL, if present, is chip telemetry only.

## Baseline

FP16 greedy decode, same prompts, same token count, same threads (`-t 4`), no draft model.

## Success threshold

Speculative decoding wins only if **all eight** held-out outputs match the baseline strings **and** median elapsed time is lower than baseline. Any mismatch fails the quality gate even if the draft path is faster.

## Stop

Stop if hashes mismatch or the runtime rejects draft flags. Keep mismatched outputs.

## TorchSpec: train the draft without materializing the entire teacher corpus

[Wang et al., TorchSpec v1](https://arxiv.org/abs/2612.40677v1), [author code](https://github.com/lightseekorg/TorchSpec). Separates frozen teacher-state generation and draft training into independently sized pools with bounded tensor streaming (Ray metadata, Mooncake payload), fragment manifests and backpressure. Reconstruct logits in trainer from final hidden state and frozen output head (less transfer, extra compute). Replay stores complete checksummed examples once on NVMe, reuses across passes. Descriptor count is not byte occupancy; outstanding dispatched samples retain tensors. One 64K Kimi sample captures 3.5 GiB EAGLE-3 or 5.25 GiB DFlash/DSpark; colocated 190 GiB exceeds GB200's 184 GiB before KV. Example 150.8M token set would need 8.65 TB; streaming buffer 1 TB across two replicas.

35 Kimi-K3 runs allocated 11,773 GPU-hours including stopped/failed runs, 79% target inference. Adding a third 16-GPU target replica when trainer limited gave only 4%, adding one trainer GPU gave 55%; Qwen3-8B fixed eight GPUs at 16K, 2/6 vs 4/4 split +25% throughput. DSpark 300K example extrapolated one pass 330 GPU-hours streaming vs 351 replay inclusive capture; two passes 660 vs 420, yet replay wall 26.3h vs 16.5h streaming (16 vs 40 GPUs). Formula replay cost P+ER vs ES; payback at E≥P/(S−R), only when S>R. Include storage and target changes; each rate one run, no colocated E2E comparison. Same serving engine DFlash2 vs disabled yields 168 vs80 output tok/s concurrency1 (2.1×), 1295 vs1113 concurrency32 (1.16×) on GB300. Acceptance length alone not throughput; verify numerical agreement and quality independently. No exact-once training recovery or small-CPU proof.

**Lab adaptation:** compare bounded batches vs offline replay of a small frozen teacher's logits/hidden states on CPU with exact model/config/token digests, complete fragments, corruption detection and explicit byte budget. Time teacher computation, output projection and student independently; test one vs multiple passes, avoid writing sensitive training material, and re-evaluate the draft on disjoint text/code under same target and sampling. Count all target forwards and validation, memory, accepted outputs and actual break-even. Prefer existing cheap draft or n-gram predictor if local training cannot pay back.
