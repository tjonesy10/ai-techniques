# X517: Raw Git object identity declaration cache

Protocol: [frozen comparison](../../docs/git-object-declaration-cache-protocol.md), published at ae4d75eb86225b948e521e98de4e2069ea6649dd before measurement. Eight real Git commits, two cold-to-warm repetitions, three arms. One lab cohort has only three additional Python blobs across the four snapshots; the external cohort has much heavier changes. No third-party code executed. Python 3.12, local CPU, process + child CPU counted; independent archive oracle recorded separately. OS cache uncontrolled; the common regression dependency download overlapped part of timing, so prefer the process CPU boundary to wall. No energy measure.

| Cohort / replay | Direct CPU | SHA cache CPU | OID cache CPU | Full blob bytes | OID blob bytes |
|---|---:|---:|---:|---:|---:|
| Lab 1 | 11.063 s | 3.426 s | 3.728 s | 25,795,828 | 6,457,259 |
| Lab 2 | 12.536 s | 3.171 s | 3.503 s | 25,795,828 | 6,457,259 |
| External 1 | 0.713 s | 0.609 s | 0.561 s | 3,733,319 | 2,818,693 |
| External 2 | 0.719 s | 0.682 s | 0.608 s | 3,733,319 | 2,818,693 |

OID acquisition reduced bytes 74.97% on lab revisions and 24.50% on external releases. It was nevertheless 8.80% and 10.46% slower than SHA cache on high-reuse lab streams; external speed gains 8.01% and 10.82%. Both caches cut 5,276 lab AST parses to 1,320 and 174 external parses to 85. OID DB 684,032 vs SHA 761,856 bytes (lab); 102,400 vs 110,592 (external). Compared to no caching OID is cheaper in all four streams, but the frozen gate required beating content cache, not merely direct parse. Do not make OID default on present evidence.

## Audit and boundaries

- Archive and raw Git tree manifests match exactly at all eight pinned sources, including every path and byte-derived Git identity. Independent AST visitor and forward traversal agree with candidate graph and reverse closure. 32,700 exact evaluated receipts across all arms and repeat streams (lab 31,656; external 1,044); 24,510 previous-revision nonmatching records and 163,500 changed-field receipt equality controls. Each test compares to the independent gold receipt, not just a candidate hash. Controls mutate fields and compare full canonical receipt; no independent cryptographic signing service or transmission was tested.
- Both deliberately damaged local cache payloads fail closed; checksums are not proof against a malicious writer altering content plus checksum. Trusted Git tree and host/DB, SHA1 object identity and local SHA256 content verification are assumptions. Cache hit declarations are not reread; current path map and graph always recomputed. No stale release claims for live providers, runtime imports or private code.
- Four of five preregistered gates. Only economic adoption fails. Warm cache may be useful when avoiding expensive remote acquisition, but no remote-network gain is established. Next use content cache on the local worker where measured, keep Git object identity as optional transport optimization when byte cost dominates. Move back to actual bounded agent handoff or predictive decision specialists rather than more near-identical cache tests.

Reproduce after obtaining the pinned commits with Git. Fetch the four external tags without checking out/executing the code:
```sh
git init /tmp/x517-smol
git -C /tmp/x517-smol remote add origin https://github.com/huggingface/smolagents.git
git -C /tmp/x517-smol fetch --depth 1 origin refs/tags/v1.22.0 refs/tags/v1.23.0 refs/tags/v1.24.0 refs/tags/v1.25.0
python -m tools.x517_git_objects . /tmp/x517-smol runs/X517-dev-001/result.json
```

Full detailed timing, stage counts and output digests in [result.json](result.json). Fresh environment timing will differ. Both source cohorts are development, not independent deployment samples. No model calls or agent-productivity measures.

Repository checks before publication: 4,459 ledger records validated, preregistrations and runs match, 61 pinned resources valid, internal links and diff clean, derived findings/frontier/site rebuilt. Full offline regression with pinned dependencies: 553 passed, one skipped (554 total).
