# Dory CPU runtime — scoped review and reproduction

A previous reproducible run used the community GGUF and llama.cpp fork at `c7a2009584dce855eb7dece379010e89f1ceb521`. On 2026-12-29 the cloud execution review rejected a bundled fresh download/build/install because third-party code review was insufficient. No new pretrained model inference occurred. Do not retry that rejected operation or circumvent it. The local written-attention work can proceed independently.

Read-only audit begun through pinned GitHub source (not a clone/build):

- [Root CMake](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/CMakeLists.txt), blob 93543defd9fd8498ae2b660c8d1b6c7077b1a6b8: common/library, tests, tools, app and standalone mtmd are separately controlled. Connect invokes a downloadable binary when enabled; prebuilt UI support defaults on. Proposed CPU library-only configuration needs those explicit opt-outs, not implicit defaults.
- [GGML CMake](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/ggml/CMakeLists.txt), blob 8d8be6517c06be81821fee56e8cc9125d9110b81 and [GGML source build](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/ggml/src/CMakeLists.txt), 20de5a864f630d163fb84c59fc6d555439712e95: backend selection, dynamic loading, compiler/linker and CPU checks; conditional Windows OpenMP installer download and extraction. Disable fetch/dynamic plugin paths for minimal Linux CPU build.
- [CPU CMake](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/ggml/src/ggml-cpu/CMakeLists.txt), 172789bd70fa474948fadb67edf7af365a093d9f: conditional KleidiAI FetchContent uses archive MD5; disable (unneeded x86 CPU). Other source probes run the compiler for ISA selection. Inspect all actually reachable branches before execution.
- [llama library build](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/src/CMakeLists.txt), 426c487411eeead95e75076f936ab4c1e2518e2a: uses all model source files plus explicit core files; source audit cannot stop at the Dory file. [Vendor CMake](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/vendor/CMakeLists.txt), 4479dafcad0c1ccd59061b42c8bcbaa2c3ca72c7, adds vendored subdirs even when common is off; review those scripts too. Root build-info/git-vars execute git metadata commands, not external model downloads.
- [MIT license](https://github.com/shan18/llama.cpp/blob/c7a2009584dce855eb7dece379010e89f1ceb521/LICENSE), e7dca554bcb802f98408383a864404e3aa4eacca. License is not security clearance.

Remaining before retry: compare pinned commit with known upstream and inspect fork-specific C++ code and build hooks; recursively inspect vendor and effective CPU configuration; use approved installed toolchain or reviewed, hash-pinned binary toolchain with no package install scripts; explicitly disable optional download/network features; verify weight SHA independently; no keys or private data in runtime environment; execute only after review and authorization. Limit evaluation to local synthetic/public prompts and separate actual model generation from any proposed executable action. Do not silently switch model or runner to evade the review.

This note is a partial review with a risk-reduction plan, not evidence that the third-party source is safe. A validated prior run is evidence of functionality, not provenance or comprehensive security review.

## Reviewed narrow CPU-only setup, December 29

Maintainer approved proceeding with a reviewed setup at 02:06 ET. The original bundled command remains rejected; review and provisioning are separate steps.

- Fetch the pinned fork as inert Git objects, verify its exact commit, and fetch its merge-parent [upstream ggml-org revision](https://github.com/ggml-org/llama.cpp/commit/616c931e4b6ea7dc8d3f59e2e056d056ffcbd8af) directly from the official upstream. Comparison: 35 files, 1,178 insertions, 226 deletions, no changed CMake scripts, shell scripts or CI workflow. Fork-specific additions are Dory conversion/metadata and recurrent graph construction, rectangular delta-net CPU/CUDA/Metal arithmetic, virtual-to-physical layer mapping and tests/docs. Reviewed the native CPU/core diff (including dimensions, strides, scratch allocation, tensor aliasing and metadata checks); GPU/Metal and Python converters are not executed. No download or process-spawn behavior identified in the CPU/core additions. This is a scoped source review, not an exhaustive audit of all unchanged upstream C++.
- Reviewed reachable root, GGML, CPU, llama, common flags, build-info, git-vars, license, win-app and vendor CMake paths. Vendor hash target is not linked into the llama library; remaining vendor targets are headers, and cpp-httplib is only included with LLAMA_BUILD_COMMON, which is disabled. Selected build is x86 Linux, CPU only; no KleidiAI, OpenMP installer, optional BLAS, server, UI, tool binaries, subprocessing, OpenSSL, network backends, tests, model conversion or external fetch. Only build target llama and its dependencies, not install/all. Build metadata runs local git; compiler check runs local gcc. No shell hooks from fork and no model data provided to build.
- Toolchain: installed Debian GCC 14.2.0 and GNU Make 4.4.1; no new package-manager installs. CMake missing from base image. Use official Kitware 4.3.2 Linux x86_64 archive; SHA256 791ae3604841ca03cb3889a3ad89165346e4b180ae3448efd4b0caa9ef46d245 matches [official release checksums](https://github.com/Kitware/CMake/releases/download/v4.3.2/cmake-4.3.2-SHA-256.txt) and [Kitware CI source](https://github.com/Kitware/CMake/blob/master/.gitlab/ci/cmake.sh). Downloaded archive verified; inspected all 8,748 archive entries and rejected traversal, links and nonregular types (none found). Extract locally without installer. Trust official Kitware release distribution, not a source audit of CMake.
- Use the normal restricted execution environment, no escalation, fresh empty HOME and TMPDIR and explicit minimal PATH (no credential variables, no tokens), no model weight during compilation. Dynamic backend loading disabled; built-in CPU registration means llama_backend_init need not call backend-load-all. Do not expose private data. Verify effective CMake cache and generated compile commands before building.
- GGUF checkpoint is data rather than executable remote Python; verify previous SHA-256 and revision before loading. This does not prove GGUF parser memory safety. Strict isolation, local synthetic/public prompts, no tools or actions from generated text. No training or arbitrary code execution from model output.

### Reproduction command (reviewed scope only)

Use a fresh temporary build directory and empty HOME/TMPDIR. Do not install packages or execute converters. Review the source and verify both upstream/fork revisions and CMake checksum before these commands; this is not permission for an unreviewed revision or another runtime.

```sh
env -i PATH=/usr/bin:/bin:/usr/local/bin HOME=/tmp/dory-isolated/home TMPDIR=/tmp/dory-isolated/tmp LANG=C.UTF-8 \
 /tmp/cmake-reviewed/cmake-4.3.2-linux-x86_64/bin/cmake -S /tmp/dory-review -B /tmp/dory-isolated/build -G 'Unix Makefiles' \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=/usr/bin/gcc -DCMAKE_CXX_COMPILER=/usr/bin/g++ \
 -DCMAKE_MAKE_PROGRAM=/usr/bin/make -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
 -DLLAMA_BUILD_COMMON=OFF -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_EXAMPLES=OFF -DLLAMA_BUILD_TOOLS=OFF -DLLAMA_BUILD_APP=OFF \
 -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_UI=OFF -DLLAMA_USE_PREBUILT_UI=OFF -DLLAMA_BUILD_MTMD=OFF \
 -DLLAMA_CONNECT=OFF -DLLAMA_OPENSSL=OFF -DLLAMA_SUBPROCESS=OFF -DLLAMA_LLGUIDANCE=OFF \
 -DGGML_CPU=ON -DGGML_BACKEND_DL=OFF -DGGML_CPU_ALL_VARIANTS=OFF -DGGML_CPU_KLEIDIAI=OFF -DGGML_OPENMP_FETCH=OFF \
 -DGGML_CCACHE=OFF -DGGML_CPU_HBM=OFF -DGGML_BLAS=OFF -DGGML_RPC=OFF -DGGML_CUDA=OFF -DGGML_METAL=OFF \
 -DGGML_HIP=OFF -DGGML_MUSA=OFF -DGGML_SYCL=OFF -DGGML_VULKAN=OFF -DGGML_WEBGPU=OFF -DGGML_OPENCL=OFF \
 -DGGML_OPENVINO=OFF -DGGML_HEXAGON=OFF -DGGML_HRX=OFF -DGGML_VIRTGPU=OFF -DGGML_VIRTGPU_BACKEND=OFF \
 -DGGML_ET=OFF -DGGML_ZDNN=OFF -DGGML_ZENDNN=OFF -DGGML_BUILD_TESTS=OFF -DGGML_BUILD_EXAMPLES=OFF \
 -DGGML_NATIVE=ON -DGGML_OPENMP=ON -DLLAMA_BUILD_COMMIT=c7a2009 -DBUILD_SHARED_LIBS=ON
env -i PATH=/usr/bin:/bin:/usr/local/bin HOME=/tmp/dory-isolated/home TMPDIR=/tmp/dory-isolated/tmp LANG=C.UTF-8 \
 /tmp/cmake-reviewed/cmake-4.3.2-linux-x86_64/bin/cmake --build /tmp/dory-isolated/build --target llama --parallel 4
```

Configuration succeeded. The generated compile plan contained 77 commands (69 C++, 8 C), including unbuilt vendor targets; the selected build target compiled only the required library dependencies. Checked generated build rules for external download/process hooks and confirmed the CPU-only backend configuration. `FETCHCONTENT_FULLY_DISCONNECTED` was unused, consistent with the selected paths not reaching FetchContent. Target llama completed in approximately 135 seconds. `readelf -d` found only the built ggml libraries and standard libc/C++/math/OpenMP/compiler libraries in the dependency chain. Probe linkage via -llama initially failed to find the library; explicit existing versioned library paths linked successfully, after verifying the files and their ELF headers (no package installations or source changes). Probe source: [x431 grammar probe](../tools/x431_grammar_probe.cpp).

```sh
env -i PATH=/usr/bin:/bin:/usr/local/bin HOME=/tmp/dory-isolated/home TMPDIR=/tmp/dory-isolated/tmp LANG=C.UTF-8 \
 /usr/bin/g++ -O2 -std=c++17 -I/tmp/dory-review/include -I/tmp/dory-review/ggml/include \
 tools/x431_grammar_probe.cpp \
 /tmp/dory-isolated/build/bin/libllama.so.1.1.0 \
 /tmp/dory-isolated/build/bin/libggml.so.1.1.1 \
 /tmp/dory-isolated/build/bin/libggml-base.so.1.1.1 \
 -Wl,-rpath,/tmp/dory-isolated/build/bin -pthread -o /tmp/dory-isolated/probe
```

Pinned [GGUF checkpoint](https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/blob/82f9f792d1194b9a57a201416a5fd491e70b924f/NVIDIA-Nemotron-Labs-Dory2.0-4B-Q4_K_M.gguf): SHA256 `ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c`. Verify all bytes after transfer, before invoking the probe. No uploaded binary/checkpoint, credentials or private inputs are retained in the repository.

### Verified smoke result

Confirmed downloaded checkpoint SHA-256 exactly matched the pin above. The local probe generated the constrained JSON answer `{"answer":"Paris"}` for a synthetic capital-city question with a grammar allowing either Paris or Rome (not forcing the answer). Both runs exited zero, 24 prompt tokens and 6 generation tokens, stopped on the complete JSON object. One loop: 19.146 CPU seconds, 4.532 elapsed seconds including process/model load, 3,236,508 KiB peak RSS. Two loops: 114.503 CPU seconds, 20.304 elapsed seconds, 3,261,548 KiB peak RSS. Concurrent lexical baseline fitting overlapped the second run, so do not infer a clean loop speed ratio. Child process resource accounting used Python standard-library subprocess and getrusage because GNU time was not installed; the attempted timing wrapper did not execute the probe. Verified smoke establishes execution, not a general accuracy or security claim. The checkpoint/runtime remain temporary local files; this is not a persistent installation. Future fresh environments must repeat the scoped verification/build as needed. The next frozen experiment is [X472](wsp-pretrained-malls-protocol.md), not a claim that more loops are beneficial.
