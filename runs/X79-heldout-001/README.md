# X79-heldout-001

Preregistered CPU comparison of pinned Qwen2.5-0.5B-Instruct GGUF FP16, Q8_0 and Q4_K_M. Held-out WikiText-2 raw test, eight perplexity chunks.

| Format | PPL | Bytes | Peak RSS KiB | Generation tok/s |
|---|---:|---:|---:|---:|
| FP16 | 16.4994 | 1,266,425,696 | 2,970,444 | 22.34 |
| Q8_0 | 16.6040 | 675,710,816 | 2,126,752 | 68.77 |
| Q4_K_M | 16.9996 | 491,400,032 | 1,605,072 | 47.33 |

Both quantized formats passed the frozen 1.05 perplexity rule. Q8_0 was faster than Q4_K_M on this CPU. This is GGUF quantization, not GPTQ, AWQ or LLM.int8. Wall energy unknown. Peak RSS was remeasured in fresh processes; see [rss.json](rss.json).
