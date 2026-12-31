# X588: causal catalog source admission, directory split fails bibliographic isolation

Frozen protocol: [source admission](../../docs/causal-realdata-source-admission.md), preregistration commit 43a40dd69e90ae6d43d86edf8f4e453dc4bf167e; implementation commit 6119a3ab310255982704887687841017e27756ea. Primary paper [2602.20571v3](https://arxiv.org/abs/2602.20571v3), §§4–6: a natural-language causal query and a separate gold identification specification, not just a scalar target. This is an independent publisher's catalog, not an independently established causal effect.

Source: [HF immutable revision](https://huggingface.co/datasets/syrgkanislab/CausalReasoningBenchmark/tree/579667ef0fd1c7a2301fe58b69377ce2d0073818). The root license is MIT for software and associated documentation; original data and replication package rights are not established. No underlying data observations, identification JSON, estimator scripts, numeric gold labels or model inference used. The catalogs include gold fields but the projector never reads them; they are not stored in this repository. Filenames reveal design classes, so the audit is not blind. Only hashed catalog projections and DOI metadata are retained.

## Frozen checks

- CSV and separately implemented JSON projection agree on 174 rows, 139 dataset paths; every referenced artifact exists in the pinned manifest (1,155 paths).
- 139 connected components using the registered directory/data/metadata/text-digest definition; 35 contain multiple rows, 35 shared-row pairs. 54 textbook components (54 rows) excluded; 8 qualification (11 rows), 12 reserve (19 rows), 65 unassigned (90 rows).
- All six registered mechanical gates pass: counts, projection match, artifact presence, directory-key split, schema, replay and mutation rejection. Exact repeated manifest SHA256 d8d2ea3f6cd6808e0899fbaa542167bd8486cf7d2d880aab5fa2f8f4361a235b. Three targeted tests passed; five deliberate malformed/duplicate/mismatched/leakage/answer-field controls rejected on separate invented fixture rows. CPU for CSV project .144s (.085+.059); JSON audit .120s (.069+.051), not an efficiency comparison.
- **Do not use the reserve.** The paper reports 73 research papers whereas the catalog has 85 research directories. That discrepancy motivated a post-freeze descriptive metadata audit, not a changed registered threshold.

## Bibliographic falsification (post-freeze)

All 85 research directories have a paper.bib and all were fetched. 80 have one DOI detectable with a deliberately narrow regex; only 69 distinct declared DOI values. Five unresolved, seven DOI values span multiple directories. Two duplicate DOI groups cross cohort boundaries, including DOI [10.1086/692669](https://doi.org/10.1086/692669), which is represented in both qualification and reserve through different design directories and case variants. DOI [10.1017/s0003055422000521](https://doi.org/10.1017/s0003055422000521) spans reserve and unassigned. One reserve directory lacks a single parseable DOI. These are *publisher-declared* identities, not verified bibliographic truth; some DOI entries may be erroneous. Directory disjointness is insufficient to establish study disjointness. The mechanical audit passes; semantic source isolation fails. No use of any qualification or reserved identification reference or numerical target.

Next: canonical publication identity admission (DOI plus title/author/year against independently located original publications; quarantine missing/conflicting references rather than guessing), merge all equivalent identities and shared data into one component, then freeze a replacement qualification/reserve split before any label access. Verify individual study rights and original source scope in qualification only. No model scoring until independently checked typed query references and genuinely disjoint groups are established. Maintain HOLD where causal assumptions are not supported.

## Reproducibility

Fetch the public HF API metadata and indicated CSV/JSON files from the pinned snapshot. Do not execute upstream code. Raw source digests:

| File | SHA256 |
|---|---|
| API metadata as observed | 631ecc72f9bde44358c4aad79c158dd10ad0e5851098d68f35502a5171cc98fa |
| LICENSE.txt | 087d876d72cddb3317ac00797368347fe0c323a7d1ded9167d4eb5b8387700fb |
| README.md | 5be7794790d137500640d3ca8993c9f98531970be33dddd0492958bd2e20b3d1 |
| causal_queries.csv | 30fca39b06c40af9f3c76d8415208470151729400e36fc78f320862c403fd9b9 |
| causal_queries.json | 1231e2e59615555688831df7b2541878e94d925874b828cf9185f847917ab702 |

Run `python tools/x588_catalog.py CATALOG.csv API.json manifest.json`; `python tools/audit_x588.py CATALOG.json API.json manifest.json`; repeat and compare bytes. `python -m unittest discover -s tests -p test_x588_catalog.py -v`. Files [manifest](manifest.json), [audit](audit.json), [bibliographic diagnostic](bibliography-audit.json). For the latter, derive sorted unique research identification parent-parent paths, store each SHA256(path), space, path on one line in index.txt, retrieve each path/paper.bib at the pinned revision to a file named SHA256(path).bib, then run `python tools/x588_bib_diagnostic.py manifest.json index.txt directory`. No bibliographic prose in the repository. No new model cost, power or adoption claim.
