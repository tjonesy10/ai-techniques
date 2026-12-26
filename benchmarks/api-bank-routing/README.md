# External dialogue routing fixture (prepared, not scored)

Primary source: [Li et al., API-Bank, EMNLP 2023](https://aclanthology.org/2023.emnlp-main.187/); authors' [MIT-declared Hugging Face data revision](https://huggingface.co/datasets/liminghao1630/API-Bank/tree/12e8158b7628c168f07e8f31fbbe3445e99f44cf). The publisher reports 314 dialogues and 753 API calls across the full benchmark; our fixture is only a restricted level-1 route-selection diagnostic, not official API correctness or response evaluation.

Pinned file: [level-1-api.json](https://huggingface.co/datasets/liminghao1630/API-Bank/resolve/12e8158b7628c168f07e8f31fbbe3445e99f44cf/test-data/level-1-api.json), 868,804 bytes, SHA-256 `0d3155c5495399836b5b1f1cc4eb6d5d50efa16b2734af50a016a158e9dd79bb`. Structural census: 399 requests; all annotated targets present; 105 catalogs of size 1, 169 size 2, 71 size 3, 54 size 4. Structural four-name unique catalog, ≤900-byte input, parseable name and current-user turn filters yield 33 cases from 12 files. Deterministic hash order selects one case per file; 5 one-user-turn and 7 multi-user-turn cases. 96 prompts = 12 cases × two context scopes × paired catalog presence/absence × opposing order. Longest is 1,264 bytes. The absent case removes the annotated tool and adds the third already available distractor, keeping three tool choices plus NONE. Alternative semantics may still be valid; later report this as annotated-target availability, not proven real-world irrelevance. Full vs current scope uses exactly the last marked User line, so evidence may be lost across lines or turns. No benchmark code, APIs, or source instructions executed.

Only tool names, source hashes, case/group hashes, options and prompt hashes are archived; no raw dialogue or API arguments republished. Rebuild from the pinned file and compare the manifest exactly:

```sh
python -m tools.api_bank_route_fixture --source /path/to/level-1-api.json --output /tmp/api-bank-fixture
cmp benchmarks/api-bank-routing/manifest.json /tmp/api-bank-fixture/manifest.json
```

Manifest SHA-256 `1f760cf41e443049ffe6c57297d68d6a3e752f73a0948ea3458e802999f9ae2a`. Next register model/lexical/router policies and acceptance metrics before running either backend; isolate unsupported-target detection from correct available-target routing; measure context stripping gains and harms separately for single/multi-turn cases. Do not change the selected set in response to scores. No model results or power measurements yet.
