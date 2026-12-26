# X233: recovering complete evidence from truncated trace results

**3/3 gates.** Reused X232 16 released transcripts, no new target fitting or semantic interpretation. Publisher result truncation can conceal complete JSON objects before the cut. Instead of rejecting every incomplete response, recover only fully decoded members of the top-level messages array with a visible terminating comma or closing bracket, and only if the publisher-style truncation marker is present. Never synthesize a missing value or missing delimiter, search nested text for structure, or treat a recovered message as necessarily understood.

| Metric | Complete JSON only | Conservative prefix |
|---|---:|---:|
| Strict demonstrable exposure / 131 | 49 | 104 |
| Exact text exposure / 131 | 55 | 115 |
| Confirmed strict previously exposed but lost | — | 0 |
| Previously unparseable calls with recovered objects | 0 | 982 |
| Newly recovered complete message objects | 0 | 1,100 |

Strict observed-result exposure rises 37.4%→79.4%, **55 additional mechanically supported matches**, illustrating why trace completeness matters before attributing failures to agents. 27 remain not confirmed by this protocol; no assertion they were unseen. All 1,197 complete parseable required results preserved. Separate artificial cuts at 256/512/1024/1536 characters of full response message arrays: 1,154 truly truncated cases, all exact complete leading object sets, 125 recovered rows. Six malformed controls rejected; 131/131 indexed/direct exact in the recovered corpus. Whole harness .278s incl synthetic tests and paired scoring; index build .063s exceeds direct brute query .002s again. Raw text not published, no task grades, no model or real communication. This is same-source development; controlled synthetic serializer moves messages to first top-level key to know object boundaries independently. Actual trace result may be truncated at other positions and missing fields remain unknown; no authority or cryptographic authentication claim.

[Protocol](../../docs/cooperation-truncated-evidence-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json). Registered 06f20e365aef63661c15039188c09ce4ea23c8f6; frozen f9a7dfe300a738b154a8f4e638236b27a4f030bb.

```sh
python -m tools.x233_run /tmp/x232/source runs/X233-dev-001/source-manifest.json /tmp/x233/audit.json
```
