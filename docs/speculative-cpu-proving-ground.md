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
