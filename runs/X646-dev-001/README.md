# X646: atomic current-source and authority publication

[Protocol](../../docs/atomic-source-publication.md) | [Actual Rust CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53181430368) | [Checks CI](https://github.com/tjonesy10/ai-techniques/actions/runs/53181430410) | [Receipt](receipt.json)

All 60 materialized cases passed. The adapter held the source generation lock through the existing provider and consumer locks and consumer commit. It published 24 local source certificates and withheld 36 cases, including six direct legacy-publish bypasses. Six actual child exits recovered without partial publication; six source writers encountered observed SQLite lock conflicts. The publisher-first cases preserve the historical receipt but withhold replay after a later alias collision. No provider releases. All 228 earlier integration rows match the recorded X644 JSON rows; all 1,152 finite Rust policy rows passed. The new step took 4.46 wall seconds on standard CPU CI; this is not a comparative performance result.

The source universe and process are trusted local fixtures; locking does not prove factual truth, distributed consistency or refinement of the entire runtime. No new model inference or operational authorization. Next compare direct composition with a small graph runner on this same bounded workload, including observed failures and overhead.
