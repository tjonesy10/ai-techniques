# X562: externally pinned source identity after schema migration

Repair-development follow-up to [X561](../runs/X561-heldout-001/README.md).
Same five releases, two files, dates, all query identities, inclusive
date semantics, direct and durable arms, independent SQL join, replays
and original six gates as [X561 protocol](cldr-source-closure-protocol.md).
The first run never completed; some raw data was opened, so this is
not a new held-out test. Freeze before completing report evaluation.

CLDR 46/47 does not embed release metadata in English identity. Rather
than infer version from absence, require an externally pinned Git
blob for each release and role (metadata from GitHub contents API
at the exact commit and path, checked against raw bytes). SHA1 is
Git object identity, not an authentication scheme. Preserve SHA256
receipt hashes; the trusted metadata manifest and HTTPS acquisition
are explicit assumptions. Supplemental release and English language
must always match. English embedded release must match if present;
absence is admitted only for the pinned 46 and 47 artifacts.
Never permit unknown future versions. Direct baseline uses the
same semantic parser on the acquired files, not the additional blob
check. Durable arm requires the Git object pin before report construction.

In addition to all original 70 acquisition/conflict controls per
replay, rehash each cross-release substituted payload and update
the proposed manifest digest (40 controls, 20 ordered pairs x 2
roles). All must still be rejected by external blob pin. Six gates
unchanged, sixth includes exact crash recovery; fifth adds all
40 regenerated-hash controls. Separate setup acquisition, original
numeric CPU, full child recovery cost and independent audit.
Report exact disposition/output hashes and changes between release
pairs, no business/legal currency interpretation, no model result.
Economic gate unchanged. No threshold tuning.
