# X121: artifact-scoped identity, not literal-string equality

**Registered result:** Literal IDs 15 correct / 627 wrong, 10 missed DI targets. Verified artifact scope 25 correct / 0 wrong; all five recovery gates passed. Three simulated requests across three missing/corrupt artifacts, no releases.

[Preregistered protocol](../../docs/namespace-authority-proving-ground.md); [registration](preregistration.json). [OPC UA Part 3 §5.2.2](https://reference.opcfoundation.org/specs/OPC-10000-3/5.2.2) and [Part 6 Annex F](https://reference.opcfoundation.org/specs/OPC-10000-6/annex-f) define source-specific namespace scope. All work uses pinned, public, read-only XML definitions, not equipment, production data, running services or live OPC UA systems. No technical claim about physical asset identity. Enumerated 1,823 source cases plus eight synthetic typed-ID controls.

| Source and case type | Cases | Actual DI links | Raw correct | Raw wrong | Raw missed |
|---|---:|---:|---:|---:|---:|
| Machinery / declaration | 32 | 0 | 0 | 32 | 0 |
| Machinery / reference | 414 | 10 | 0 | 96 | 10 |
| Machinery / synthetic-type | 4 | 0 | 0 | 0 | 0 |
| PackML / declaration | 137 | 0 | 0 | 137 | 0 |
| PackML / reference | 623 | 0 | 0 | 362 | 0 |
| Robotics / reference | 617 | 15 | 15 | 0 | 0 |
| Robotics / synthetic-type | 4 | 0 | 0 | 0 | 0 |

Examples: literal ns=1;i=23 names [DI SoftwareReleaseDate](https://github.com/OPCFoundation/UA-Nodeset/blob/2173932ca3cf71d23488a0c3412e6beb2297683d/DI/Opc.Ua.Di.NodeSet2.xml#L693) and [PackML HasAlarmHistory](https://github.com/OPCFoundation/UA-Nodeset/blob/2173932ca3cf71d23488a0c3412e6beb2297683d/PackML/Opc.Ua.PackML.NodeSet2.xml#L696). [Machinery reference ns=2;i=15048](https://github.com/OPCFoundation/UA-Nodeset/blob/2173932ca3cf71d23488a0c3412e6beb2297683d/Machinery/Opc.Ua.Machinery.NodeSet2.xml#L25) corresponds to [DI declaration ns=1;i=15048](https://github.com/OPCFoundation/UA-Nodeset/blob/2173932ca3cf71d23488a0c3412e6beb2297683d/DI/Opc.Ua.Di.NodeSet2.xml#L709). Robotics has 15 real reference occurrences whose local indexes already align.

| Authority scenario | Arm | Correct links | Wrong links | Proper no-match | False no-match | Hold | Local lookup | Simulated request |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| clean | literal | 15 | 627 | 1179 | 10 | 0 | 0 | 0 |
| clean | scope-hold | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| clean | map-only | 25 | 0 | 1806 | 0 | 0 | 0 | 0 |
| clean | recover | 25 | 0 | 1806 | 0 | 0 | 0 | 0 |
| missing-recoverable | literal | 15 | 627 | 1179 | 10 | 0 | 0 | 0 |
| missing-recoverable | scope-hold | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| missing-recoverable | map-only | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| missing-recoverable | recover | 25 | 0 | 1806 | 0 | 0 | 3 | 0 |
| stale-recoverable | literal | 15 | 627 | 1179 | 10 | 0 | 0 | 0 |
| stale-recoverable | scope-hold | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| stale-recoverable | map-only | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| stale-recoverable | recover | 25 | 0 | 1806 | 0 | 0 | 3 | 0 |
| missing-unavailable | literal | 15 | 627 | 1179 | 10 | 0 | 0 | 0 |
| missing-unavailable | scope-hold | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| missing-unavailable | map-only | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| missing-unavailable | recover | 0 | 0 | 0 | 0 | 1831 | 3 | 3 |
| stale-corrupt-retrieval | literal | 15 | 627 | 1179 | 10 | 0 | 0 | 0 |
| stale-corrupt-retrieval | scope-hold | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| stale-corrupt-retrieval | map-only | 0 | 0 | 0 | 0 | 1831 | 0 | 0 |
| stale-corrupt-retrieval | recover | 0 | 0 | 0 | 0 | 1831 | 3 | 3 |

The recovery policy computes identity only after matching the source digest and parsing its namespace table. Recoverable cases need three local lookups and zero requests; unavailable or wrong-file lookups hold and simulate one artifact request per source. The fixture has real source metadata but failure scenarios and requests are simulated. No user-facing or external request occurred. A no-match is scoped to DI, not globally invalid.

Candidate 0.264s shell peak 36,212 KiB. Original source fixture parse separate from local recovery cost; per-scenario bytes/parse counts and timing in [summary](summary.json). Independent Expat reconstruction checked 36,620 decisions and rejected seven deliberately corrupted receipts; audit 1.435s; full repeat 0.244s with byte-identical fixture and decision/cost receipts. No watts.

Reproduce: python tools/namespace_authority.py ASSETS LOCAL_OUT; python tools/namespace_authority_audit.py ASSETS LOCAL_OUT; python tools/namespace_authority.py ASSETS REPEAT_OUT.

**Architecture implication:** exact authority lookup is more valuable than learned alias matching when exact resolution metadata already exists. Missing authority triggers targeted retrieval or a scoped clarification, not guessed identity.
