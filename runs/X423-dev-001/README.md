# X423 — integrated persistent worker accelerated analytics week

[Protocol](../../docs/persistent-worker-week-replay.md) · [milestone](../../docs/persistent-worker-milestone.md) · frozen main `f2af7e949892dfc8307ab4eb19e1d50ec5d42e2f`.

First W0 vertical slice executes three concurrent report obligations across seven logical days and four frozen synthetic source-data seeds, with actual subprocess starts, SQLite source updates, requirement conflicts, missing scopes and receipts. All registered gates passed. It uses no LLM: trusted structured observations are given, rather than inferred from prose. The result is not a calendar week or proof that small models beat large models.

| Independent audit | Outcome |
|---|---:|
| Exact decisions and persisted state counts | 84/84 |
| New locally verified report receipts | 48 |
| Correct exact reuse decisions | 24 |
| Necessary clarification requests | 12 |
| Exact daily retries | 28/28 |
| Forced process exits with rollback | 4/4 |
| Conflicting day retries rejected | 4/4 |
| Deliberate audit corruptions rejected | 4/4 |

On each successful run the worker examines current requirement and source revisions, holds incomplete/contradictory requirements, and creates a local receipt only after actual SQL and separate row arithmetic agree. All prior event and report identities remain stored. Old requirements do not override current ones. A source update schedules new reports without a fresh user ticket. The full-history oracle derives the expected decisions independently of the candidate projection and SQL. It uses the same synthetic fixture generator; no external domain validation.

Campaign wall 2.3385s, parent CPU 0.0709s, child CPU 2.2785s, child peak RSS 14,080 KiB; includes 28 day processes, 28 retry processes, four crash processes and four conflicting retry processes. Independent audit CPU/wall 0.00318s. Repeat wall 2.3427s, parent CPU 0.0652s, child CPU 2.2858s, audit 0.00345s; byte-identical trace. Peak is max individual child RSS, not summed RSS. No measured power or USD. Exact reference is the outcome baseline, not a timing-matched execution baseline.

Limits: only structured inputs, known report scopes and COUNT/SUM syntax; no WAIT repetition (every ambiguity resolved by next day), no independent provider authentication, no real external publication, no neural routing, Rust or Lean integration. Test receipt digest binds fixture identity/revisions/value; it is not a MAC. No claim of actual calendar-duration work; W1 text adapter, W2 comparative model study, W3 Rust/Lean correspondence and W4 live trial remain outstanding. Next freeze text paraphrases and ambiguous/conflicting proposals, evaluate actual Dory/Inkling model adapters and equal-information plain-context baseline. Toolchain absent on current host; solve through pinned build/runtime or authorized CI instead of claiming proofs.

Reproduce:
```sh
python -m tools.x423_persistent_worker /tmp/trace.json
python -m tools.x423_persistent_worker_audit /tmp/trace.json
base64 -d runs/X423-dev-001/trace.json.gz.b64 | gzip -d > /tmp/archived-trace.json
cmp /tmp/trace.json /tmp/archived-trace.json
```

Repository regression: 377 tests, 376 passed, one skipped; corpus, preregistration, resource, site, internal-link and diff checks passed.
