# X653: durable independently anchored public contract

[Protocol](../../docs/durable-source-admission.md) | [Actual Rust CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53203006101) | [Materialized results](compiled-source.json)

All 90 preregistered cases passed across three independently pinned SPDX releases and two exact IDs. The self-pin control published 24 claims, including 18 with altered source bytes (12 with unchanged answers). The historical-manifest arm published 24 intact or properly recovered claims and held 42 others: 18 before provisioning, 24 later for source mutation, revoked reads, wrong projection or attempted legacy bypass. Twelve real child exits recovered; six source writers encountered SQLite lock contention, and all six later replays held after source mutation. All 502 prior integration rows and 240 graph replay rows equal their committed prior artifacts, and 1,152 Rust policy rows pass. X653 wall time 7.369 s on standard GitHub CPU CI; no overhead comparison or power measurement.

The source pin is independently recorded from X568, not a publisher signature. The Rust executable checks the typed workflow and effect policy; Python checks source bytes and orchestrates SQLite. This is neither proof of the actual implementation nor operational authority or a distributed guarantee. No third-party code was run and no source corpus is redistributed.

Next: combine the source contract and authorization boundary into an immutable trusted adapter configuration; compare with direct, exact read-only execution rather than continuing to expand fixture complexity. Apply the frozen-specification and independent practical-performance gates in the [22:00 scan](../../docs/research-scans/2027-01-01-2200.md).
