# X237: prefix result identities are visible far more often than full JSON

**4/4 gates.** Same-source development census of 52 released model traces across 25 tasks, 1,561 publisher send markers across 24 tool labels. No source actions or model inference. Look only for a complete, terminated top-level ID string in an explicitly marked truncated result. Record a digest, never treat it as authentication, delivery, tool success, final parsed JSON semantics, or a task-completion certificate.

| Source result admission | Count |
|---|---:|
| Full JSON with unique top-level string ID | 78 |
| Newly observed terminated prefix ID | 515 |
| Full object without top-level ID | 784 |
| Not admitted by either parser | 184 |
| Total send markers | 1,561 |

Observable ID records rise **78 to 593**, 7.6× as many, without claiming all tools use this schema. Of 177 Gmail send markers, just 2 with full JSON ID, 175 with intact prefix IDs. Of 290 reply markers, 39 full and 251 prefix. Slack send results have a different shape; no top-level ID observations, and no claim of failed tool calls. The eight exact-recipient X236 send markers all have prefix IDs; original strict X236 result remains unchanged and does not establish semantic delivery.

All 4,449 artificial prefix cases constructed from full unique-key JSON match separate member-boundary oracle, including 338 observed IDs. Zero complete-ID regressions; eight controls pass; 593 digest-only ordinal observations unique and repeat byte-identical. Whole local analysis 0.463s and 25816 KiB peak RSS. Timings exclude source acquisition, no power measures. This recovers facts about visible trace prefixes, not missing suffixes: a later duplicate key in a missing suffix cannot be excluded; an incomplete response may have other errors. No raw source text, identifier or contact details published.

[Protocol](../../docs/cooperation-result-id-recovery-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [digest receipts](id-observations.json). Freeze d55aed9cd21b19a52858e166593ac83ea5a836ab.

```sh
python -m tools.x237_run
```

Next: independently check a bounded tuple extractor with explicit first-release and receipt-scope distinctions. Fresh source validation needed before adoption; never silently promote a prefix identifier to a delivery receipt.
