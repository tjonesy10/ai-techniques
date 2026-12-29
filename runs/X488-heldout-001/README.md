# X488 — complete authenticated source revision witnesses

**Six of six frozen gates** in a finite synthetic domain. 6/6 gates. 48 correct releases, 24 holds, 408 rejected controls, 12 provenance-only fresh receipts, 294,912 domain rows independently reconstructed. Narrow/stable/provenance: 192 changed indices vs 147,456 full rows, 15.6x faster than authenticated full scan; 1.52x slower than direct comparison. Broad proof 4.46x snapshot bytes and 3.08x CPU. Synthetic committed table; no opaque-program equivalence claim.

[Protocol](../../docs/wsp-incremental-certificate-protocol.md) · [Scores](score.json) · [Audit](audit.json) · [Receipts](receipts.json.gz).

A prevetted old truth table and trusted latest source identity are prerequisites. Unchanged Merkle subtree hashes witness equality; changed leaves carry both value and evidence revision, and the same traversal reconstructs *both* pinned roots. A valid proof of the wrong snapshot is rejected. A typed patch changes only enumerated candidate indices: the union of source changes and candidate patch must agree. It does not certify opaque executable changes or establish human authority. All 12 hidden omitted flips and 12 revoked sources hold. All 408 negative cases (360 stale/altered/extra/mismatched controls, 48 omitted-source certificates) reject. A new version requires a new receipt even with unchanged root; old receipt remains historical. Independent audit reconstructs both full roots and expected outcomes and checks recorded control outcomes; it does not replay all serialized proof bytes. Identical semantic digest on repeat: `fe6b52f95f118bd1bb57f7bf5bd164925a6dc547678c1ad91e16635b55d4fa15`.

| Family (12 each) | Verified changed indices | Witness bytes | Full snapshot bytes | Incremental CPU s | Full CPU s | Direct CPU s |
|---|---:|---:|---:|---:|---:|---:|
| stable | 0 | 1,176 | 467,082 | 0.00331 | 0.16693 | 0.00621 |
| sparse | 96 | 67,273 | 467,011 | 0.01356 | 0.16439 | 0.00693 |
| broad | 18,432 | 2,081,389 | 467,041 | 0.43376 | 0.14085 | 0.00809 |
| hidden | 96 | 65,061 | 466,967 | 0.01625 | 0.18332 | 0.00808 |
| provenance | 96 | 65,207 | 466,986 | 0.01467 | 0.16037 | 0.00759 |
| revoked | 0 | 65,298 | 466,992 | 0.00680 | 0.15480 | 0.00001 |

Narrow/stable/provenance acquisition 192/147,456 changed indices (0.13%); two row records per changed leaf plus unchanged subtree digests. Wire footprint 133,656 vs 1,401,079 bytes (JSON, not compressed), a 90.5% reduction. CPU 0.03154 vs 0.49168 s, direct 0.02073 s. Initial root building 0.33617 s on these 36 cases; full comparison doesn't charge source tree update or receipt issuance, favoring full. The incremental time includes update with O(N) tree pointer copy, issuance, JSON encode/decode, verification and receipt digest, not a separately persisted post-release candidate table. Both arms share the initial trust premise and have in-memory data, no real I/O latencies. The sparse source keeps a full commitment tree (8191 x 32 = 262,112 raw digest bytes per version before Python overhead), plus source and verifier old rows. Broad updates should use full scan instead; proof is slower and larger. Revocation is prechecked by verifier but issuer still builds a witness in this run; not a recommended production path. Direct comparison is a strictly cheaper local baseline except stable; it does not authenticate changed provenance. No distributed signing, transactional publication, source authority establishment, real model, or power claim.

Primary/repeat full process CPU 3.724/3.595 s, peak RSS 18,212/18,284 KiB; independent audit CPU 1.156 s. Audit checks 72 histories, 294,912 indexed rows and 408 recorded control outcomes. No paid compute.

Reproduce:
```sh
python3 tools/x488_cert.py /tmp/x488-primary.json
python3 tools/x488_cert.py /tmp/x488-repeat.json
python3 tools/audit_x488_cert.py /tmp/x488-primary.json /tmp/x488-repeat.json /tmp/x488-audit.json
```

Next: explore external SpecPath contract histories and audit authentic source change events. A hybrid verifier should choose full scan for broad updates by a predeclared cost rule, and maintain a revision-bound table through durable CAS. A changed source contract must not automatically authorize arbitrary edits to opaque weight arrays.
