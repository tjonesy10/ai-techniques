# OpenWALDO: reproducible training corpus and model-build infrastructure

Reviewed 2026-12-28 from [project site](https://openwaldo.org/), [corpus architecture](https://openwaldo.org/corpus/), [training lifecycle](https://openwaldo.org/training/), [WALDO CLI](https://github.com/openwaldo/waldo) (README blob `dfc50809bc6bf0a075e2d9791ec6cbf58f618a55`) and [public corpus index](https://github.com/openwaldo/waldo-index) (root index blob `49656af0d9652170492515942e30dc9530986ae9`). The project's "first" designation is its own positioning, not an independently established historical claim. No software installed, shards downloaded, model trained or governance participation initiated.

## Why it matters here

Our [teacher-generated curriculum](teacher-generated-curriculum.md) needs a licensed source corpus and accountable, reproducible data transformations. WALDO offers infrastructure that may eliminate the need to build that layer ourselves:

- Community-reviewed Git index records origins, rights assertions, converter, canonical format, record/token/byte inventory, and SHA-256-addressed Parquet files in separate object storage.
- Model compose specifies architecture, optional immutable starting weights, exact data mix and filters, stage order, training budget, seeds, checkpoints and evaluation. Hardware-specific backend resolution is separate. The CLI README reports MLX, PyTorch and TorchTitan backends, forecast, resume, validation and model export; not tested here.
- Four linked BOMs bind corpus selection, origin, actual run and release. Keep this design for both teacher/student experiments and independently accepted compound-system runs.
- Distinguish recorded assertions, identity/integrity checks and defined validation checks. A hash does not prove a license, absence of sensitive data, dataset quality, benchmark exclusion, or model correctness. DCO and public review make claims attributable, not automatically valid. The CLI code is Apache-2.0; underlying corpora have separate rights.

## Specific starting points: publisher-index claims

Counts below are reported by the manifests, not observed downloaded objects; reference tokenizer is cl100k_base, not necessarily our chosen student's tokenizer. Exact source and canonical artifact hashes are separate in each manifest.

| Candidate | Manifest evidence | Recommended use / caution |
|---|---|---|
| [Lean Mathlib](https://github.com/openwaldo/waldo-index/blob/main/math/mathlib/mathlib.yaml) | Blob `73cb110b6a06d8103ecb73864241de4c203cad31`; Mathlib v4.32.2, upstream revision 905b95818eb32af7874a58b427f50c1711a5e96c; asserts Apache-2.0; 8,264 documents, 32,163,758 reference tokens, 21,727,207 encoded bytes. | Strong candidate for Lean/text proof research. Split by theorem/file/dependency family, keep evaluation solutions out of pretraining selection, and verify theorem success with pinned Lean, not a model judge. |
| [TinyStories Reference Quarter](https://github.com/openwaldo/waldo-index/blob/main/core/synthetic/tinystories-reference/tinystories-reference.yaml) | Blob `e46529ea420088c92b68071f80d239cb977bde86`; pinned first of four original training shards, validation excluded, CDLA-Sharing-1.0 asserted; 509,625 records, 108,786,022 reference tokens, 151,046,264 bytes. | Small-language-model control, not broad capability. Review dataset license and redistribution/derivative obligations. |
| [LibreTexts via Common Pile](https://github.com/openwaldo/waldo-index/blob/main/core/common-pile/libretexts/libretexts.yaml) | Blob `94520a75b54add248f821c3002854adf8eb8368d`; 40,042 records, 84,274,363 reference tokens, 109,222,781 bytes; seven distinct asserted license categories, including public-domain, attribution and share-alike. | Possible STEM and explanatory reference anchors; select by independently reviewed per-record rights, not all mixed records. |
| [Cosmopedia v2](https://github.com/openwaldo/waldo-index/blob/main/core/synthetic/cosmopedia-v2/cosmopedia-v2.yaml) | Blob `c663469d44846a60eff4ba42113c167a94ba4b65`; 104 upstream shards pinned at 3ba9d605774198c5868892d7a8deda78031a781f; assertion ODC-BY-1.0, explicitly warns that contents derived from web seeds may have separate rights. | Published synthetic-corpus comparison, not original verified curriculum. Manifest records duplicate/repetition detectors and redaction indicators; these are not guarantees. Use appropriately permitted subset only, no bulk extraction. |

The root index also covers code, government/law, mathematics, science, and post-training. Core links Common Pile, TinyStories, Cosmopedia, and reference material. The site live counters were not available in the fetched page; do not report total library size or assume every object is retrievable.

## Integration proposal

1. Pilot a **small, read-only manifest validation** and exact selection on an independently licensed corpus (Mathlib is a useful candidate), after reviewing CLI source, pinning its version, confirming Go/runtime availability and storage/network policy. Verify hash/size and record counts if the object is authorized and accessible; never upload or contribute externally without explicit instruction.
2. Give our existing experiment harness a small portable training spec, content-addressed input manifest, typed rights/evidence disposition, and stage receipts. Compare with WALDO's compose/BOM format before creating a competing format. Distinguish planned versus consumed tokens, rejected examples, licenses, data and model origin, generator prompt/version and test split.
3. Freeze a small text-first curriculum experiment consisting of audited reference material, independently authored exercises and verified newly generated examples. Baselines: reference-only, mixed fixed curriculum, matched-token procedural data, and optional later adaptive curriculum. Model initialization, data snapshot, tokenizer, seeds, update count, compute limits and outcome checks must be reconstructable. Record held-out performance and actual cost, not forecast alone.
4. If tool readiness or rights are uncertain, preserve the original source reference and continue with self-authored synthetic data. Do not claim a byte hash verifies legal rights, permission to redistribute, or semantic truth. We may adopt WALDO components where they save engineering work without replacing our existing verified runtime or requiring paid compute.
