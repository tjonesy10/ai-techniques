# X46-heldout-001: source IDs survive external paraphrases

Preregistered 13978e55ec234fa5005f940fab4bb19d57ef342b; fixed external **transport** workload, no model calls or correct-answer scoring. All 65 publicly authored HiddenBench tasks and original author-provided paraphrases, pinned and hash-verified from [AgentEcho](https://github.com/EonHao/AgentEcho/tree/c82d4d5c14785ca36d19d061e9c5aa5ddc4bca50) (MIT; HiddenBench data separately MIT). No source text copied into our receipts. Each task at four agent counts and two wording variants: 520 scenarios, 2,600 policy outcomes. All five policies delivered all distinct source IDs: 520/520 each. Independent reference reserialized every frame, verified full received digest and counts, and rejected five negative controls. Python 3.12.16; 0.350 s evaluator and 0.619 s verifier for the entire batch, no per-policy timing or power.

| Agents | Wording | Full bytes | Best ID protocol bytes | Savings |
|---|---|---:|---:|---:|
| Native | verbatim | 145,886 | 60,900 push | 58.3% |
| Native | reworded | 154,287 | 60,900 push | 60.5% |
| Native+2 | verbatim | 223,536 | 79,920 push | 64.2% |
| Native+2 | reworded | 237,261 | 79,920 push | 66.3% |
| 8 | verbatim | 305,369 | 94,296 offer | 69.1% |
| 8 | reworded | 325,016 | 94,296 offer | 71.0% |
| 17 | verbatim | 655,249 | 145,241 offer | 77.8% |
| 17 | reworded | 701,254 | 145,241 offer | 79.3% |

Source ID protocols relay only the 188 hidden units missing from deciders across the 65 tasks. Reworded text hash push delivers all 4,188 records at 17 agents and costs 845,309 bytes (+20.5% vs full); hash offer uses 311,434 bytes and 938 deliveries. Source offer 145,241 bytes, 188 deliveries, 1,416 messages vs full 1,040. All source IDs have one received wording; alternative phrasings are intentionally not retained. This is correct only when shared canonical provenance is trusted and one rendering suffices. If phrasings contain materially different evidence we would need verification or retain both. The supplied mapping is privileged; no claim of automatic paraphrase matching.

Two protocols trade off catalog replication vs two-phase request overhead: push cheaper at native/native+2, offers cheaper at 8/17. A simple size-based switch is a hypothesis for a different workload, not a validated adaptive policy. Full messages can still win latency-sensitive workloads; extra message charges matter. No actual network, coordination wall-time, prompt tokens or dollars measured. Treat distinct source coverage as necessary but insufficient for decisions, not the benchmark's accuracy. Native-vs-added agents share content by construction, so increased saving is conditional on this high-overlap workload.

## Reproduce

Pinned [benchmark](https://raw.githubusercontent.com/EonHao/AgentEcho/c82d4d5c14785ca36d19d061e9c5aa5ddc4bca50/data/raw/hiddenbench/benchmark.json) (published SHA-256 matches) and [rewordings](https://raw.githubusercontent.com/EonHao/AgentEcho/c82d4d5c14785ca36d19d061e9c5aa5ddc4bca50/data/derived/rewordings.json) must first be saved locally. Evaluator enforces both SHA-256 values:
```sh
python3 benchmarks/hiddenbench_transport/evaluate.py benchmark.json rewordings.json > /tmp/x46.json
python3 benchmarks/hiddenbench_transport/verify.py /tmp/x46.json benchmark.json rewordings.json
```
Archived derived receipts lossless gzip/base64, exact decode and independently reverified:
```sh
python3 -c 'import gzip,base64,pathlib;print(gzip.decompress(base64.b64decode(pathlib.Path("runs/X46-heldout-001/receipts.json.gz.b64").read_bytes())).decode(),end="")' > /tmp/x46-archive.json
python3 benchmarks/hiddenbench_transport/verify.py /tmp/x46-archive.json benchmark.json rewordings.json
```
Next: independent semantic checking on real small-model answers (whole task versus distributed partial evidence), separate source extraction and decision quality, compare single decision model and team architectures at matched total cost. No use of gold answers in routing.
