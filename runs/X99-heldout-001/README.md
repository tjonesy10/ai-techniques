# X99: bounded public text retrieval benchmark

**Protocol:** [registered design](../../docs/local-embedding-retrieval-proving-ground.md), [preregistration](preregistration.json), [pinned asset manifest](assets.json). Protocol commit `fed12204be801a0547e19d5347860b4f66314402`; frozen implementation commit `4cbca3d0ba6633bdd631cf0202a60962b313a349`. Actual run 2026-12-26T00:35:40.132658+00:00 to 2026-12-26T00:41:21.337508+00:00 UTC. One CPU thread. 80 SHA-selected public test queries, 89 distinct known-positive docs plus 512 fixed distractors (601 total). This is a relevance-conditioned subset, not full BEIR SciFact. See original [SciFact license](https://github.com/allenai/scifact/blob/master/LICENSE.md) (claims/annotations CC BY 4.0, corpus ODC-By 1.0) and pinned BEIR mirror (card metadata CC BY-SA 4.0). No raw dataset text redistributed.

## Results

| Method | nDCG@10 | Recall@10 | MRR@10 | Hits | Build s | p50 query ms | p95 query ms | Payload MiB (lower bound) | Registered gate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| bm25 | 0.8138 | 0.8896 | 0.7973 | 72/80 | 0.040 | 0.209 | 0.517 | 0.443 | baseline |
| tfidf | 0.8590 | 0.9000 | 0.8510 | 72/80 | 0.747 | 12.651 | 14.359 | 11.405 | baseline |
| mini | 0.8515 | 0.9250 | 0.8282 | 74/80 | 18.756 | 2.769 | 3.807 | 22.840 | fail |
| modern | 0.8599 | 0.9250 | 0.8426 | 74/80 | 148.449 | 20.487 | 25.877 | 145.133 | fail |
| hybrid_mini | 0.8651 | 0.9208 | 0.8555 | 74/80 | 18.796 | 2.979 | 3.952 | 23.283 | PASS |
| hybrid_modern | 0.8781 | 0.9333 | 0.8640 | 75/80 | 148.490 | 19.815 | 26.605 | 145.576 | fail |

MiniLM + BM25 RRF passed the registered task-specific gate: nDCG@10 .86507 vs BM25 .81375 (+.05132), recall .92083 vs .88958, 74 vs 72 hit queries, build 18.796s, median 2.98ms. ModernBERT + BM25 has highest nDCG .87815 and recall .93333, 75/80 hits, but build148.49s exceeds 120s gate. Standalone MiniLM/ModernBERT gains .03770/.04619 miss +.05 gate. TF-IDF .85900 is competitive with the standalone models and cheaper to build. No broad claim; try full corpus and a new domain, and compare cheaper text-first hybrids.

Cost at this tiny workload: cold build dominates an 80-query batch. Build + batch-score seconds/hit (excludes standalone sorting and audit, see timing boundary) is 0.0007 BM25, 0.0223 TF-IDF, 0.2582 hybrid MiniLM, 2.0139 hybrid ModernBERT. Warm quality and amortization matter, not just headline accuracy. Raw sparse bytes are lower-bound estimates, not comparable to actual RAM. Report full measured candidate/audit/repeat cost including failures: 175.365/1.108/164.632 s; CPU 176.016/1.006/165.269 s. Peak observed child 1404028 KiB. No wall power or monetary estimate. No paid API.

## Independent verification

Auditor independently selected IDs from pinned qrels and corpora, sorted and reviewed 288,480 score positions, checked all 480 method-query top-10 rankings (4,800 entries), independently recalculated metrics, verified RRF scores, rejected six corruptions (IDs, ranks, metrics, missing, qrels, fusion). Receipt and all six score arrays were byte-identical on repeated inference, no independent architecture reimplementation. Receipt SHA-256 `316ca5507b6e42adf02b7acfceba6602a1175b5d93c1dfa4d37b7c236b907882`. Scores array digests in [summary](summary.json); matrices can be regenerated, not redistributed. The encoded receipt stores only IDs, rankings, qrel associations and aggregate scores. Synthetic readiness compared masked mean pooling to ModernBERT exported sentence vector (max abs difference 2.24e-8 after normalization).

## Reproduce

Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, scikit-learn 1.8.0, PyArrow 25.0.1; optional ONNX Runtime 1.23.2 and Tokenizers 0.22.1. QInt8 AVX512 MiniLM requires supported CPU; ModernBERT int8 ONNX. Install only on an approved local machine with adequate disk and RAM. Assets ~180 MB plus runtime. Verify all hashes before measurements.

```bash
python runs/X99-heldout-001/fetch_assets.py /tmp/embassets
# With pinned required Python packages installed in /tmp/embeddeps:
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python runs/X99-heldout-001/run_local.py
base64 -d runs/X99-heldout-001/receipt.json.gz.b64 | gzip -d | sha256sum
```

The recorded runner uses candidate tool [local_embedding_retrieval.py](../../tools/local_embedding_retrieval.py) and independent [rank/label audit](../../tools/local_embedding_retrieval_audit.py) with 600-second / 4 GiB child RSS stop conditions. Outputs in /tmp/x99-a and /tmp/x99-b. Run only in a fresh working environment; outputs are overwritten. Use model card query prefixes and masked pooling, not raw pretrained ModernBERT vectors.

## Limitations and next steps

One relevance-conditioned public SciFact test slice; all known positives for 80 selected queries plus 512 distractors, 601 docs; qrels incomplete and model pretraining overlap unknown. Truncate whitespace to 120 words and tokenizer to 256; 5 MiniLM docs truncated further. Both quantized ONNX artifacts, no FP32 control, no EmbeddingGemma 2 or Gemini API. Model loading and raw vector payload plus estimated sparse array and vocabulary bytes exclude tokenizer/runtime overhead and input corpus; timings one CPU thread, candidate stores both models concurrently; child peak not per model. Single-query 20 fixed queries, score/rank measured; batch timings exclude rank for standalone arms. Independent auditor verified exact ranking from score arrays and qrel metrics, not independent embedding inference; byte-identical repeat same runtime not independent cross-device replication. Physical power unknown.

MiniLM RRF is a promising text-first candidate for broader retrieval tests, not a new default. The larger Nomic ModernBERT run is genuine but not accepted at the registered operating point. EmbeddingGemma 2 text-only remains open; no model weights downloaded because no verified compatible bounded runtime. Extend to full SciFact and an unseen non-scientific domain, evaluate time-aware memory and exact state checks; prioritize world-model learning next per maintainer.
