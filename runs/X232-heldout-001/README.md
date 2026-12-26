# X232: what was demonstrably exposed to the agent?

**3/3 gates.** Sixteen fresh public Cooperation Bench model transcripts, eight task IDs disjoint from X230. No task grade, rubric, raw text or third-party code used for evaluation. 131 post-start observer-labeled Slack inbound messages addressed to the represented employee. A subsequently recorded Slack history/search tool result supports exposure only when exact text, sender name and local event time match. Strict proof of a trace result is not proof of model attention, semantic response, or actual authentication. A missing match is **not** evidence of nonexposure.

| Structural visibility policy | Count / 131 |
|---|---:|
| Observer assumes message arrival was known | 131 |
| Subsequently returned exact text only | 55 |
| Subsequently returned exact text, sender and time | 49 |
| Not confirmed by strict check | 82 |

Of 2,314 qualifying read call records, 1,197 contained the required parseable JSON structure; 1,117 did not. 606 text-bearing result rows, 565 had sender profile and timestamp fields. Exact strict matching confirms 49 results; 6 text-only matches lack required binding. Remaining 76 had no exact text match on these two captured tools. Other surfaces, incomplete/truncated JSON, delayed reading, or genuine nonexposure can explain missing matches. No model comparison or task failure attribution. 49 confirmed matches time-of-day lag median 25s (0–859s; no cross-day inference). Index and separate direct brute matcher (shared result parse) agree for 131/131 strict + text-only first-read ordinals. Six hostile controls rejected; no pre-event matches. 3,650 brute result-row visits, 135 indexed bucket ordinals and 49 candidate checks. Index build 18.856 ms, indexed query .629 ms; direct query .642 ms, so **direct scan is cheaper at this small scale** when index construction is counted. Both exclude shared decoding/parser work from query comparison; whole harness .129s. No model invocation or external action.

This narrow test supports separating observed external events from evidence delivered to an agent, then separately recording comprehension, authority and completion. A ledger must not assume an unverified arrival was understood or acted on.

[Protocol](../../docs/cooperation-observability-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [ordinal matches](matched-ordinals.json). Registered 6b171917d9c8e65c34816836819edf92faba5e5b; frozen 41bfeccfa7e7dea3b993bca8fe21e347957e9366; source pin d68ccb15eb79d1da6aac0e45bdc8d51d6a8333df.

```sh
# Download exact manifest paths at pinned publisher revision to /tmp/x232/source by basename.
python -m tools.x232_run /tmp/x232/source runs/X232-heldout-001/source-manifest.json /tmp/x232/audit.json
```
