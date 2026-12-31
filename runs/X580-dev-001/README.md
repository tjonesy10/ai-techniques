# X580: CLadder causal source admission

**Result:** source and 24-row causal choice cohort admitted, all six integrity gates passed. 12 development rows and 12 reserved rows, four per rung in each. All 24 use distinct model IDs, story IDs and normalized full prompts; six graph families repeat across splits, so this is not structure-disjoint or contamination-free. No labels used for selection, no model inference.

The author's [v1 archive](https://github.com/causalNLP/cladder/blob/3d2d1169b4b939a09048a6a75956c8972a93cc38/data/cladder-v1.zip) (7,168,720 bytes, Git blob 6e575fdb82e617103a60bc8ecc1a8a9ce4957d57) SHA256 9fdae052b1ebe4ee6a19fdfb3e1eb88a381c7345df394cea524bcce97e2349b3. [MIT LICENSE](https://github.com/causalNLP/cladder/blob/3d2d1169b4b939a09048a6a75956c8972a93cc38/LICENSE) SHA256 5729188929e6873096ebe9623ae6ecb2164cb5d0acec10805cb4a463ff8fd05a. [README](https://github.com/causalNLP/cladder/blob/3d2d1169b4b939a09048a6a75956c8972a93cc38/README.md) SHA256 ded750c842b056aecd45887551218e5af19a30d95f12ee02aff654f9c8e0843a. Source archive is 91.23 MB expanded; no extraction or execution. Read paper P-cladder, primary source docs and publisher schema. The Hugging Face mirror has additional v1.5 CSVs and no explicit license field in inspected metadata; the inspected mirror revision is not interchangeable with the original archive.

| Variant | Rows | Distinct normalized prompts | Exact normalized prompts also in balanced |
|---|---:|---:|---:|
| aggregate | 10,560 | 9,297 | 1,915 |
| anticommonsense | 10,392 | 8,772 | 2,771 |
| balanced | 10,112 | 8,917 | 8,917 |
| commonsense | 10,392 | 8,676 | 2,689 |
| easy | 10,560 | 9,257 | 2,000 |
| hard | 10,556 | 9,248 | 1,971 |
| noncommonsense | 10,240 | 8,837 | 3,457 |

The balanced source contains 5,268 model IDs (from all 7,064 model records), 47 story IDs and 10 graph families; 1,561 rows participate in duplicate full-prompt groups and were excluded (8,551 eligible rows). The normalized overlap is exact, not semantic equivalence or independent-sample count. IDs are only unique within a file (cross-variant ID overlap also recorded). Do not simply use different publisher variants as independent assessment splits.

Qualification has 3 correlation, 3 ATE, 2 NIE and one each marginal, collider bias, ETT and NDE. Reserved has 4 ATE, 2 correlation, 2 marginal, 2 deterministic counterfactual, one NIE and one ETT. This is a development diagnostic, not a representative estimate. Gold and reasoning fields share source JSON, but selection and replay never access them. No manipulation of public test examples was performed.

## Reproduce

[Protocol](../../docs/cladder-source-admission.md), prereg frozen locally 8e36bc6 before archive download and remotely 66b35cfe75d6261451f92ec961fa293af45fde56 before inventory measurement. [Main implementation](../../tools/x580_cladder.py), [separate reader and recount](../../tools/audit_x580.py). Download only the pinned ZIP, no package install or upstream execution. Run from root:

    python3 -m tools.x580_cladder --input /tmp/cladder580/source.zip --output /tmp/x580.json
    python3 -m tools.audit_x580 --input /tmp/cladder580/source.zip --receipt /tmp/x580.json --output /tmp/x580-audit.json

[Source manifest and frozen cohort](results.json), [audit](audit.json). Independent reader used a separate join and normalization and reconstructed the digest of 10,112 prompt records plus exact group-filtered selection; five corruptions rejected. Schema/archive checks in primary; other variant aggregate counts not independently recounted. Main CPU 5.144 s/wall 5.156 s; separate CPU 1.366 s/wall 1.370 s. Download separate, not timed precisely. No power measurement.

Next freeze a qualification-only decision protocol: independent source/SCM reasoning verification of the published labels before activating a model; if numerical groundtruth does not independently reconcile, quarantine rather than infer. Compare yes/no options reversed (and explicit no-answer-in-menu control where the correct choice is omitted); both Dory depth and Eos are possible, but avoid tuning on this cohort. Do not consume the reserved answers until a separate frozen assessment. Exact typed causal solver/verified source-based calculation remains the strong baseline. Public training contamination unknown.

All seven repository validators passed (4,792 ledger rows, 63 pinned resource entries). Full unit suite 713 tests, 712 passed and one skipped; focused three regressions passed separately. No paid resources used.
