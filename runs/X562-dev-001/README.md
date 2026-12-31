# X562: externally pinned acquisition across an actual schema migration

[Protocol](../../docs/cldr-blob-acquisition-protocol.md) and blob manifest
were prespecified at main 9500e775f9a9940ab077a2caddde699dd060beeb.
This is development repair on the same five releases partially opened
in [X561](../X561-heldout-001/README.md), not new held-out evidence.
Each of ten files matched independent GitHub commit/path metadata
and local Git object digest. The version field disappeared from
the English payloads in CLDR 46 and 47. External immutable source
identity plus required internal locale/supplemental release checks
admit these exact artifacts without assuming absent metadata is truth.

| Measure | Forward | Reverse |
|---|---:|---:|
| Typed queries per arm | 5,320 | 5,320 |
| Correct accepted direct and closed | 5,320 each | 5,320 each |
| Direct CPU seconds | 0.03936 | 0.03084 |
| Closed CPU seconds | 0.06237 | 0.04523 |
| Rejected changed output hashes | 5,320 | 5,320 |
| Held acquisition/conflict attempts (70 + 40 rehash) | 110 | 110 |
| Actual abrupt child exits | 10 | 10 |
| Combined parent peak RSS KiB | 20,804 | 20,500 |
| Child CPU seconds, recovery tests | 0.633 | 0.708 |

Independent SQL temporal join matches every receipt/disposition
in both arms and both orders: 21,280 row results, 10,640 wrong
output-hash tests. All six integrity gates pass; 20 abrupt exits
recover exact single immutable batches. Each of 80 regenerated
manifest substitutions is rejected by the external role-specific
blob pin. Direct baseline is 1.58x / 1.47x cheaper in CPU per
accepted result; economic adoption fails. Child recovery overhead
is separately measured and would widen the cost gap if charged
to routine publication. Raw acquisition ~5.44s from prior run;
API metadata check separate and not included in either arm.

Of 1,064 region/date identities per release, four change at each of
43→44, 44→45 and 45→46; zero change at 46→47 despite both file
digests changing. Overall 12 changed and 4,244 unchanged consecutive
query values. Value-equivalent report revisions are not interchangeable
as evidence. The closed envelope binds both source hashes. No
permission, cryptography, distributed trust or legal tender claim:
the fixture controller and pinned Git metadata are trusted, Git
object SHA1 is identity, not a signature. Report digest guards
accidental corruption, not an adversary who can change the trusted
adapter. No text interpretation or trained model. Keep direct
parse-once on unversioned local tasks; use source closure where
durability and reproducible provenance are required.

```sh
python3 -m tools.x562_cldr_report /tmp/x561-src /tmp/a.json
python3 -m tools.x562_cldr_report /tmp/x561-src /tmp/b.json --reverse
python3 -m tools.audit_x562 /tmp/x561-src /tmp/a.json /tmp/b.json /tmp/audit.json
```

Next: generalize acquisition based on externally declared input
contracts, and qualify independently on a new versioned source
with true schema migration. Do not retune this repair cohort.
User-shared LastKV is a promising separate architecture follow-up;
see [research resources](../../docs/kv-cache-research-resources.md#lastkv-cross-depth-recurrence-and-shared-history).

Final validation: 4,678 ledger records, 61 distinct pinned dataset
resources, preregistration, generated findings/frontier/site, internal
Markdown links and clean diff checks. Full suite: 669 tests,
668 passed and one skipped. No paid compute or power measurements.
