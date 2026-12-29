# X501 source-only admission preflight: stop before fitting

[Sol 6.2 synthesis](../../docs/research-scans/2026-12-29-sol-decision-synthesis.md), [metadata-only selection](shards.json), [source audit](source-audit.json), [selected source identities](cohorts.json.gz).

The independent-group admission gate failed. This preflight is **not** a fitted experiment, preregistered model run, or score result. It reads only `id, task, split, env` columns and never opens any training, calibration or held-out label. All 24 selected files matched published exact size and SHA256; manifest SHA256 is 4cf85cd71752794ab71e34a82f91eb22b768ee5fa90d282c0793d290dcd31d10. Data revision f747432d4bb1c5ccc435a19cd7e812556347728c; card SHA256 d35b2a73ca6f5d0c7298ce4301e0b50465e1399b964fad3f94181b78860aae56. Compressed bytes 243,182,011 within 256 MiB.

| Cohort | Raw rows | Normalized stem groups | Selected after exact cross-cohort exclusions |
| --- | ---: | ---: | ---: |
| Train | 60,000 | 658 | 656 |
| Validation | 2,469 | 32 | 32 |
| Matched test | 3,118 | 37 | 37 |
| Shifted test | 2,906 | 34 | 34 |
| Total | 68,493 | 761 | 759 |

Required ≥128 independent validation/matched-test/shifted-test groups and ≥64 tuning/calibration groups each. Each validation half contains just 16 groups; matched and shifted test have 37 and 34 groups. 6,024 held-out rows reflect only **71 distinct normalized question stems**, not 6,024 independent cases (roughly 85 configurations/question). Even exact group estimates fail the minimum before stricter near-duplicate/history audits. Two train stem groups collide with later cohorts. No gold, teacher labels, features or fitted models were read or trained; no accuracy/calibration metrics computed.

Conservative parser groups same normalized question stems even if options differ; recognizes sequential A./(A)/A) lists, otherwise normalizes full body. These are exact-normalized groups, not guarantees of semantic independence. Subject and filename stem are not interchangeable; report actual groups and lineage. Do not use counts of option configurations as independent degrees of freedom.

Reproduction (pinned data, no source helper):
```sh
python tools/x501_select.py /tmp/swe-manifest.json runs/X501-source-preflight-001/shards.json
# Download the 24 exact shard paths from the manifest's pinned HF revision.
# x501_preflight checks bytes and SHA256 before reading projected columns.
python tools/x501_preflight.py runs/X501-source-preflight-001/shards.json /tmp/swe-x501 runs/X501-source-preflight-001
```

## Next action

Do not relax the group gate or optimize on held-out labels. Redesign the sampling budget using the observed **source-only group counts**, not correctness. One option: spread the 256 MiB evaluation payload across all 77 validation and 77 test shard stems before drawing a source-disjoint subset; use a separate training-data budget and explicitly distinguish benchmark/cluster transfer from matched evaluation. Freeze the amended cohort design, exact duplicate and near-duplicate checks, history leakage exclusions and minimum groups before reading labels. If computing enough same-stem train shards is prohibitively expensive, preregister a new cross-cluster-only study rather than imply matched data. This is a sampling-design blocker, not a hardware or API permission blocker.
