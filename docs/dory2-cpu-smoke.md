# Dory2.0-4B CPU execution smoke test

December 26, 2026 UTC. This is a successful load/decode check, not an accuracy study or a preregistered comparative experiment. Same checkpoint, simple raw text completion, one prompt. No GPU, paid jobs, or power measurements.

- Model: community [Q4_K_M quantization of NVIDIA Dory2.0-4B](https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/blob/82f9f792d1194b9a57a201416a5fd491e70b924f/NVIDIA-Nemotron-Labs-Dory2.0-4B-Q4_K_M.gguf), revision `82f9f792d1194b9a57a201416a5fd491e70b924f`, 2,763,124,960 bytes, SHA-256 `ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c` verified against Hub linked ETag. Community quantization is not NVIDIA's official BF16.
- Model terms: [OpenMDW 1.1](https://openmdw.ai/license/1-1/). No weights redistributed.
- Runtime: [NVIDIA model-card recommended llama.cpp fork](https://github.com/shan18/llama.cpp/tree/c7a2009584dce855eb7dece379010e89f1ceb521) pinned to `c7a2009584dce855eb7dece379010e89f1ceb521`. Upstream [PR 32766](https://github.com/ggml-org/llama.cpp/pull/32766) is draft; do not assume a stock release supports Dory2. Reviewed the architecture loader, the example and CPU-only build configuration; no credentials forwarded or downloaded UI activated.
- Hardware: reported Intel Xeon Platinum 8573C CPU, 9 logical CPUs visible, ~9.7 GiB system RAM, six inference threads, 512-token context, greedy sampling, 8 generated tokens, no offload. Raw prompt: `The capital of France is`.

| Loops | Executed layers | Attention KV allocation | Peak RSS (GiB) | Decode tok/s | Wall seconds incl. load |
|---:|---:|---:|---:|---:|---:|
| 1 | 52 | 12 MiB | 3.05 | 10.54 | 2.420 |
| 2 | 76 | 18 MiB | 3.07 | 7.17 | 2.836 |
| 4 | 124 | 30 MiB | 3.10 | 4.43 | 3.280 |

All three exited zero and continued with Paris. Internal decode rate counts seven single-token evals; the full prompt-plus-generation rate was 8.60, 5.80 and 3.60 generated tokens/s. Short outputs and filesystem cache state mean these times are not robust performance estimates. One-loop initial attempt preceded the repeat (10.13 tok/s, 3.074 seconds, 3,195,780 KiB peak RSS); initial wrapper failed to decode binary bytes in the logs after inference exited zero, then was corrected. An earlier wrapper could not find /usr/bin/time and had not started inference. No failed inference outcomes omitted. Outputs and compact receipts are under [resources/dory2-cpu-smoke](../resources/dory2-cpu-smoke/).

## Reproduction

Obtain the pinned weight file above and the documented runtime repo/commit. Build only the CPU library, using CMake 4.3.2, Ninja 1.13.0 and the local GCC toolchain:

```sh
cmake -S /path/to/llama.cpp -B /path/to/llama.cpp/build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_COMMON=OFF \
  -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_TOOLS=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_OPENSSL=OFF \
  -DGGML_CUDA=OFF -DGGML_NATIVE=ON -DGGML_CCACHE=OFF
cmake --build /path/to/llama.cpp/build --target llama --parallel 7

for loops in 1 2 4; do
  python tools/dory2_cpu_smoke.py --runtime /path/to/llama.cpp \
    --weights /path/to/dory-q4.gguf --output /tmp/dory-smoke --loops "$loops"
done
```

The committed driver was separately executed successfully at one loop (2.975 seconds, 3,196,300 KiB peak RSS, same output). The driver verifies both runtime revision and weights digest, adapts the pinned upstream example locally, compiles it, records stdout/stderr, and measures the child process separately. The next substantive research experiment should preregister unfamiliar text reasoning and tool tasks, matched input/decoding, one/two/four loops and both cache modes, strict independent correctness, total generated tokens, setup and compute per accepted result. This smoke test only proves local execution and functioning loop override; it cannot establish reasoning gains, long-context capacity, or energy efficiency.
