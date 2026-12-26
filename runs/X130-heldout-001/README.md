# X130: actual multi-provider score traces, frozen selective review

**Decision:** do not automatically add another model or trust calibration-era reviewer rankings. The selected pair improved agreement with official venue decisions by only 1.67 percentage points, missing the gate; selective second opinions did not beat equal-budget random allocation by the required amount. The pair did improve alignment with human normalized ratings, a different task. No new inference or model call.

[Protocol](../../docs/empirical-review-panel-protocol.md) · [Registration](preregistration.json) · [Independent summary](summary.json) · [Publisher resource](https://huggingface.co/datasets/stanjsx/llm-review-panels/tree/caf4ddf98f6df9960cb2ed0b0d3e57787baefe31).

## Actual source and split

Four provider model keys common across the published score tables, first review/run 0 only. From 1,404 manifest papers, 526 calibration (200 ICLR2021, 145 ICLR2022, 181 NeurIPS2022) and 600 contemporary test (200 each ICLR2025, ICML2025, NeurIPS2023). Excluded 276 withdrawals and two incomplete papers; no cross-split overlap. Official accept/reject label and normalized human mean are distinct imperfect reference judgments, not truth, and paper/model training contamination may exist.

Calibration chose GPT-5.6 Terra primary (.50 threshold), GLM-5.2 strongest other and best complement (.55 pair mean threshold). On held-out contemporary venues:

| Policy | Decision correct / 600 | Balanced accuracy | Hypothetical reviewer calls |
|---|---:|---:|---:|
| Calibration-primary GPT-5.6 Terra | 374 | 62.33% | 600 |
| Calibration-selected pair of GLM-5.2 and GPT-5.6 Terra | 384 | 64.00% | 1,200 |
| Margin-selected second review | 383 | 63.83% | 900 |
| Calibration-value-selected second review | 377 | 62.83% | 900 |
| Eight hash-random matched policies | 379.25 mean | 63.21% mean | 900 each |
| GLM-5.2 single (frozen individual threshold) | 397 | 66.17% | 600 |
| Gemini 3.1 Pro single (frozen individual threshold) | 414 | 69.00% | 600 |

Other models were known but not selected by older calibration. Gemini's contemporary result is a retrospective observation, not prospective selection evidence; the best full pair on those test venues (68.33%) was still below the best single. Selected pair had per-venue accuracy 69.5/55.0/67.5 vs primary 71.5/55.5/60.0 (ICLR2025, ICML2025, NeurIPS2023). The improvement was uneven. All ten single/pair policies in summary; do not pick a new best after testing and describe it as a valid held-out winner.

Agreement-only: 331/600 agreed individually, 251/331 aligned with official outcome (75.83%); **80 unanimous wrong**. Both wrong 13.33%, independent product 12.74%, error phi .0257 pooled; ICLR2025 shared error 12.5% vs independence9.12%, ICML2025 13.5% vs16.69%, NeurIPS2023 14.0% vs12.8%. Dependence varies by venue and thresholds. Alignment with continuous human mean: pair Pearson .4525 / MAE .09849 vs primary .3784 / .15969. Better score agreement is not necessarily better accept/reject decision.

## Verification and resource accounting

All 10 fixed policy ×600 test decisions plus 10 partial policies ×600, 12,000 test decisions independently regenerated; SQL source join, threshold fit (190 calibration cutoffs), per-venue/pooled metrics and exact second-call counts independently checked. Six deliberate corruptions rejected, deterministic receipt repeat exact. Candidate .361s / 42,080KiB, repeat .332s / 42,084KiB; SQL/NumPy audit .298s / 49,244KiB. Historical model-call count is a hypothetical resource proxy, not actual inference cost, latency, tokens or power. Three of five gates pass (full gain and partial gain fail). Receipt SHA-256 `45aaa5152398ae0d60f819c8daadaf4e1a292ee477953aede54ea9d411780ab5`. No raw source texts, scores, paper IDs or per-item judgments redistributed.

```sh
python tools/empirical_review_panel.py DATA OUT
python tools/empirical_review_panel.py DATA REPEAT
python tools/empirical_review_panel_audit.py DATA OUT REPEAT
```

Data and manifest file mappings/pins are in protocol; DATA files named by group (`iclr2021.csv`, etc.). Next: preserve actual source bytes and durable board history, no longer only hash receipts. For model review calibration, use fresh target-domain labels and protect random auditing, not historical consensus alone.
