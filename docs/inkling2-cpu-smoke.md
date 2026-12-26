# Inkling 2 Mini CPU execution smoke test

December 26, 2026 UTC. A successful execution check, not a preregistered comparative experiment. No GPU, paid jobs, images or power measurements.

- Official [Thinking Machines model card](https://huggingface.co/thinkingmachines/Inkling-2-Mini/blob/5703cc202c340ac1bfcaa761345d5fd4cfc1d21c/README.md) (Apache 2.0): 26.4B total, 3.4B active, 5.4B effective active parameters with three passes through the 12-layer core of its 24-layer MoE. The original mixed NVFP4/MXFP8 checkpoint is approximately 20 GB, and the author recommends 32 GB memory for Apple Silicon or GPU deployments.
- Tested [Unsloth IQ1_S GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/blob/8078d149286eec7193795413b9e0643da6d11fa1/Inkling-2-Mini-UD-IQ1_S.gguf), revision `8078d149286eec7193795413b9e0643da6d11fa1`, exactly 7,764,293,056 bytes; SHA-256 `17a7ff34acb0e1fe878309962458e0633172c7f93ffe3b1c4f5f6b317dc317db` matches the pinned Hub LFS hash. This is a very aggressive mixed quantization, not the official checkpoint. Text GGUF only; no separate vision projector.
- Runtime: [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/9835ebd03ce75497e8c6ab04397d1ef4a5c47ebe) commit `9835ebd03ce75497e8c6ab04397d1ef4a5c47ebe`, CPU-only build. Reviewed the upstream loop architecture loader/graph, simple example and build options. The loader reports three fixed passes, layers 6 through 17 repeated, 48 logical layer slots, 128 experts, eight selected per token. Unlike Dory's tested adjustable loop count, this GGUF declares its loop count fixed; do not assume arbitrary depth is supported.
- Hardware: 9 logical CPUs visible, Intel Xeon Platinum 8573C (see /proc/cpuinfo), 9.7 GiB system RAM, no swap; six inference threads, 512-token context, greedy decoding. Raw text prompt: `The capital of France is`.

| Metric | Observed |
|---|---:|
| Generated tokens | 8 |
| Exit code | 0 |
| End-to-end wall seconds (load + inference) | 8.513 |
| Process peak RSS | 7,855,108 KiB (7.49 GiB) |
| Process CPU seconds | 35.937 |
| Prompt eval time / tokens | 1.693 s / 5 |
| Decode time / evals | 5.047 s / 7 |
| Decode tokens/s (runtime) | 1.39 |
| Generation tokens/s including prompt | 1.18 |
| Combined attention KV allocation | 96 MiB |
| Recurrent state allocation | 3.66 MiB |

Output begins with "Paris." then continues into another sentence. [Raw output and process receipt](../resources/inkling2-cpu-smoke/) are stored alongside the selected runtime log lines. These numbers represent a single short raw prompt where files were hashed immediately before inference (page cache can be warm). Neither quality retention from IQ1_S nor performance on long context is established.

## Reproduction

Download the exact pinned GGUF and clone the exact runtime revision above. Build with CMake 4.3.2 and Ninja 1.13.0:

```sh
cmake -S /path/to/llama.cpp -B /path/to/llama.cpp/build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DLLAMA_BUILD_COMMON=OFF \
  -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_TESTS=OFF \
  -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_SERVER=OFF \
  -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_UI=OFF \
  -DGGML_CUDA=OFF -DGGML_VULKAN=OFF -DGGML_OPENMP=ON
cmake --build /path/to/llama.cpp/build --parallel 6
python tools/inkling2_cpu_smoke.py --runtime /path/to/llama.cpp \
  --weights /path/to/inkling-iq1s.gguf --output /tmp/inkling-smoke
```

The driver verifies both input revisions, adapts the MIT-licensed upstream simple example, compiles locally, and measures inference in a separate child process with a 180-second timeout. The next research step is a preregistered text/reasoning/tool-use suite, with exact answer verification and comparison to less compressed variants when enough RAM or authorized GPU compute becomes available. Do not infer relative intelligence or energy from the Dory and Inkling smoke tests.
