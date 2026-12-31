# Recurloop Transformer: recurrence in two dimensions

[Recurloop Transformer: Superposition Across Depth and Tokens](https://arxiv.org/abs/2612.03907v1), primary full text reviewed December 31. Author-reported evidence.

Shared core recurrence across depth is combined with cross-token continuous-state feedback. A clean current-token embedding pathway remains separate from a gated, RMS-rescaled feedback pathway; dynamic hyper-connections mix these at every core iteration. Naively adding a single feedback stream worsens matched-compute 113M validation CE (2.098 plain looped, 2.102 additive, 2.118 multiplicative) and QA BPB (1.321, 1.338, 1.370). The two-stream architecture attempts to preserve token identity without preventing history fusion. Training uses finite causal right-shifted passes, primarily two, rather than unbounded recurrent computation. Passes align across token positions without a sequential training loop.

## Quality and cost

* Fixed dataset, matched 400M validation loss: 0.418× looped baseline FLOPs (84B available tokens, smoothed/interpolated trajectory); fresh-data study reports up to 2.0× FLOP efficiency. Single H100 measured iso-loss training speedups 1.64–1.85×. Raw training throughput is lower for a recurrent token and memory higher (Table 4, 400M looped 78.9k tok/s and 32.4 GiB, Recurloop 29.2k and 51.4 GiB); fewer FLOPs to a target loss is a distinct claim.
* Appendix E.4, matched-FLOP CORE22 gain 113M +0.89 points [−0.20,1.94], 400M +2.71 [1.70,3.71], 766M +2.55 [1.45,3.59], 1.3B +8.15 [7.08,9.21]. Smallest model's paired item-level interval includes zero; intervals are not independent training-seed uncertainty.
* At 1.3B, 130B training tokens, ten-task mean 55.65 vs Qwen3.5-2B-Base 53.60 (external training budget undisclosed); not universally better across all tasks. Across three FLOP-matched models (dense 561B tokens, looped 275B, Recurloop 130B), independently constructed benchmark scoring reported +15.20 points over looped on Boxes, +3.87 CRUXEval-O Direct; same BF16 greedy evaluation, 716 worlds and 800 Python functions (Appendix F.4). These are meaningful learned-state probes, not perfect memory or general world modeling.
* Full-prefix K=2 Parallel KV (T=8) uses a separate cache for each pass so each new token's passes can batch; matches finite training horizon and avoids recomputing earlier prefixes. Four-task generation +7.6 points at 1.3B; Table 5 H100 batch 1, 128 decode steps: 1-pass 159.5 tok/s and TTFT 111.4ms; 2-pass full-prefix 148.1 tok/s and 220.1ms; doubles KV payload. 3-pass full-prefix 146.1 tok/s, 329.9ms, triples KV. The claimed 18.9–23.3× speedup is against naive full-prefix recomputation, not a standard dense model; 87–93% of same-model single-pass speed. No CPU or 20W measurement. GPU memory-bandwidth amortization may not transfer.

## Artifact admission

[Upstream source pinned c09c0768](https://github.com/zgcagi/Recurloop/tree/c09c0768f03eb2798aa5ecbb83811c8275ff08ce): README describes reference PyTorch SDPA decoder, fast Triton/CUDA engine, model definitions; explicitly uses custom remote code for Transformers. Root LICENSE lookup returned 404. [HF collection](https://huggingface.co/collections/zgcagi/recurloop) contains public, ungated model revisions with F32 safetensors:

| Model | Revision | Total repo bytes |
|---|---|---:|
| [113M](https://huggingface.co/zgcagi/Recurloop-113M) | c6b9444e9deeb0b50be565567275f249634f4712 | 456,310,158 |
| [400M](https://huggingface.co/zgcagi/Recurloop-400M) | 4b183f9eaabac703853637b45b7d0fd1ac5199bf | 1,603,117,822 |
| [766M](https://huggingface.co/zgcagi/Recurloop-766M) | 877b64fd121e6d56aacbb12f2392adec8af5e5cb | 3,068,774,774 |
| [1.3B](https://huggingface.co/zgcagi/Recurloop-1.3B) | 8225ac174cc749f799b39054f1432721c8227dcc | 5,176,332,150 |

[Training data](https://huggingface.co/datasets/zgcagi/ZGCM-Recurloop-Data) revision f99c1cd25e08d04f2ed8e69d22f23e6e3d385e8b, 266,898,950,586 bytes. HF metadata did not list a license for any of the five. No checkpoint or data downloaded and no custom code executed. Establish license and audit/port reference implementation before running anything.

## Decision

Promising architecture for our text-first looped model research, with a practical 113M entry point and a stronger but still small 400M candidate. Qualify weights/implementation and use fresh semantic state-tracking tests, adding held-out symbol and sequence-length shifts and direct exact baseline. Compare matched one-pass/finite two-pass/three-pass against ordinary recurrence, strict cache parity against full recomputation, CPU/wall and total RSS including duplicated KV; do not assume GPU results carry to CPU. Preserve typed external evidence and revision checks; latent state cannot authorize or replace source memory. Start with 113M for numerical parity, then qualify 400M competency, not a new from-scratch pretraining run. X584 remains immediate.
