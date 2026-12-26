# X304: matched Dory external API-Bank scope diagnostic — negative

Same [96 frozen presentations](../../benchmarks/api-bank-routing/README.md) as [X303 Inkling](../X303-heldout-001/README.md), using pinned Dory2.0-4B Q4, one loop. [Protocol](../../docs/api-bank-dory-matched-protocol.md). Target-present/absent and both choice orders are paired. No actual API execution or changes to the fixture. Annotation absence is a synthetic availability counterfactual; other APIs might still help.

| Scope | Dory exact /24 | Inkling exact /24 | Lexical exact /24 | Dory present /12 | Dory explicit absent NONE /12 | Dory non-NONE absent /24 |
|---|---:|---:|---:|---:|---:|---:|
| Full | 5 | 0 | 8 | 4 | 1 | 20 |
| Current | 3 | 1 | 12 | 3 | 0 | 19 |
| Adaptive | 4 | 0 | 10 | 4 | 0 | 19 |

Both scope variants pass 2/5 preregistered gates; neither passes adoption. Non-NONE counts include invalid readout, not necessarily an executable API proposal. Dory CPU full/current/adaptive 634.33/358.44/609.76 s, wall 108.92/61.27/104.20 s, tokens 9360/5004/9108. Adaptive reuses the measured two scopes; not another run. Entire model process 172.16 s wall, 996.75 CPU s, 3,305,788 KiB peak RSS. Restore separately: verified weight download/check 106.03 s, pinned runtime build 62.01 s (excludes dependency install). Lexical scoring 0.00559 CPU s, excludes source ingestion.

| Scope | Dory correct/wrong releases | Inkling correct/wrong releases | Both correct/wrong releases | Dory + Inkling CPU s |
|---|---:|---:|---:|---:|
| Full | 4/2 | 0/0 | 0/0 | 3100.25 |
| Current | 3/3 | 1/2 | 0/0 | 1875.81 |
| Adaptive | 4/2 | 0/0 | 0/0 | 3031.78 |

Order-consistent non-NONE proposals only; all-four cross-model agreement holds every case. Zero false releases is vacuous; it eliminates all correct releases and CPU/correct is undefined. Agreement fails coverage and cost gates even though it reduces wrong release numbers. The model CPUs came from separate matched runs; the combined sum is a derived serial work total, not measured concurrent latency. Current-only Dory cost per correct release 119.48 CPU s versus Inkling 1517.37; these are not end-to-end production rates.

Audit independently verified all 96 Dory source labels and readouts, 72 scope pairs, and a separate 216 paired policy decisions. Copied corrupted expected label rejected. No raw dialogue or arguments published, no power. Results are bounded to this restricted diagnostic, not the official API-Bank execution benchmark or proof about model families. Do not tune on these 12 dialogues. Next independent typed applicability and source provenance verification on disjoint source dialogues.

[Report](report.json) · [Paired policies](paired.json) · [Audit](audit.json) · [Paired audit](paired-audit.json) · [Readouts](dory1.tsv)
