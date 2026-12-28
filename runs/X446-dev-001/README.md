# X446: Verified source data does not verify language intent

[Protocol](../../docs/persistent-worker-capacity-text.md) · [Frozen authored texts](fixtures.json) · [Complete receipts](metrics.json)

Six of seven gates passed; the strict parser **failed** the 85% useful-correctness gate. All 405 decisions per arm were independently recounted against authored intent labels and two separate parsers of official Federal Reserve G.17 capacity utilization data. Each fixture was replayed at three publication checkpoints.

| Metric | Permissive first match/default | Strict slot contract |
|---|---:|---:|
| Exact intent and source decision | 180/405 (44.4%) | 333/405 (82.2%) |
| Real local authenticated report settlements | 258 | 84 |
| Wrong-intent settlements | 138 | 0 |
| Correct settlements | 120 | 84 |
| False abstentions (includes future-release waiting) | 36 | 72 |
| Route-only CPU seconds | 0.00996 | 0.01417 |

The striking failure is that **all 138 wrong-intent settlements were valid typed source computations**. The Rust authority gate, signed fixture observations and SQLite current-vintage checks cannot infer the user's intended series, measurement, month, or date from a wrong proposal; all checked what they were given. The permissive parser wrongly defaults missing fields and accepts requests that conflict or are outside the narrow contract. The strict parser avoids these 138 false settlements in this fixture, but refuses two valid paraphrase/correction variants per key, missing its own coverage threshold. Do not deploy either parser as general intent authority.

Actual public source data: 24 stage-group cells across the two releases from the capacity-utilization table, a family disjoint from X445. All normalized table rows matched between lxml and stdlib HTMLParser, and all independent fixed-column/label extractions matched. Raw fetched page wrapper digests differ from X445, so X446 pins the complete normalized table instead; the observed raw hashes are in the receipts. Local source revision invalidation is deliberate simulated policy; no real report sent and no production authority. The query set is authored with the candidate and is not independent natural language; repeated replay stages are correlated, not 405 independent users. No neural model, no comparison to a larger plain agent, no power inference.

Full repeat digest `f8e61b2850d75b4c67c5cf607e2491daf6be42ff1701e4e19f57b9f6a44232b0`; both deliberate trace corruptions detected. Both complete runs and audits took 1.904s wall, 1.236 parent + 0.735 child CPU seconds, 29,968/28,512 KiB peak RSS (excludes acquisition/build).

## Reproduce

Fetch November and December releases from the protocol into S as nov.html and dec.html; normalized table bytes must match. Build the pinned receipt gate as X445. In the repo root:

```sh
python3 -m tools.x446_capacity_text --source "$S" --gate "$B/receipt_gate" --out "$B/metrics.json"
```

Next: independently sourced or held-out text prompts with correction/ambiguity and actual frozen Dory candidate, use a separate user-intent check or confirmation before relying on a typed result. Quantify accepted correct outcomes and false clarification cost. Do not tune on these 135 requests.

Repository validation: 3,780 records; 55 pinned resources; preregistration, Markdown and generated artifacts valid. Full test suite 431 tests (430 pass, one skipped); three targeted adapter tests passed.
