# X127: standalone source sufficiency, related NEI, and missing source

**Decision:** do not automatically release semantic judgments from this model. All three standalone semantic gates failed. Distinguish unavailable evidence (an exact operational fact) from related evidence that may be insufficient (an uncertain semantic judgment). Use the compact model to propose or prioritize review, not to authorize a fact.

[Protocol](../../docs/open-evidence-sufficiency-protocol.md) · [Registration](preregistration.json) · [Independent audit summary](summary.json).

## Results on genuinely annotated rows

The fresh selection contained 101 calibration groups (199 rows) and 311 test groups (619 rows), plus 100 separate unavailable/wrong-source controls. Several rare families could not fill their preregistered caps; no replacements. Test families: support–NEI 150 pairs, refute–NEI 8 pairs, support–refute 150 pairs, singleton NEI 3. Actual class counts (REFUTE, SUPPORT, NEI): 158/300/161. Earlier selected pages, claims, evidence and IDs excluded; all eligible real dev row overlap excluded from test; see the source census in summary. These are source-relative labels and not external fact verification.

| Metric | FP32 | QUINT8 AVX2 |
|---|---:|---:|
| Correct standalone rows | 350/619 | 347/619 |
| Balanced accuracy | 58.42% | 57.59% |
| Refute recall | 55.70% | 53.16% |
| Support recall | 50.00% | 50.67% |
| NEI recall | 69.57% | 68.94% |
| Related NEI recall | 109/158 | 109/158 |
| Both labels correct, support–NEI | 48/150 | 50/150 |
| Both labels correct, refute–NEI | 2/8 | 1/8 |
| Both labels correct, support–refute | 45/150 | 41/150 |
| Blind decisive predictions on unavailable controls | 28/100 | 32/100 |
| Exact source guard holds | 100/100 | 100/100 |

Neither global nor predicted-class confidence gate met the calibration requirements for either model. Therefore zero releases under those policies; precision undefined, **not** 100%. Balanced-accuracy, related-NEI and release gates failed. Availability, INT8 accuracy and INT8 time passed. Reweighted results remain undefined for gated precision; full confusion and cohort-specific metrics in summary.

## Resource and independent verification

918 sequence pairs/variant, 51,503 untruncated tokens; 82,232 padded. FP32 328,649,957 model bytes; INT8 82,823,063. CPU scoring 25.968s vs 11.043s (2.35×); repeat 27.436s vs 15.932s (1.72×). Peak worker RSS 688,736 vs 391,388 KiB; repeat 670,964 vs 393,508. Loading/digest costs separate in summary. Independently rebuilt source grouping, all 1,836 model input/output receipts, all decisions and thresholds, 7 deliberate corruptions rejected. Fresh matched batched forward delta zero; single-item INT8 max delta .64617, zero inspected label flips; FP32 zero. Both complete worker repeats byte-identical under the fixed batch contract. Audit 6.865s and 747,532 KiB. No wall power or new training cost.

Pinned output receipts (SHA-256):
- prepared: `bb2e0386890b21f51f15cdfc81d847755ccef8407ad0acdea30c9ca4514241ad`
- scores: `f3e572204a30c5ee28fa81778ef15ac0bf1607e284ba2192a37eb66640e1896c`
- FP32: `69e170acd6c68eded9938f214a46b07376b83f678fece7162d9ed25f1a049770`
- INT8: `7d2df5757104d461f124394830e5904ad0a7fe6091bddb2d4bedff1885995d9e`

Regenerate using same licensed data/model pins from X125 and X126; raw texts/weights not redistributed.

```sh
python tools/open_evidence_sufficiency.py prepare DATA X125_RECEIPT X126_PREPARED OUT
python tools/compact_nli_revision.py worker MODEL OUT/prepared.json fp32 OUT
python tools/compact_nli_revision.py worker MODEL OUT/prepared.json int8 OUT
python tools/open_evidence_sufficiency.py score OUT/prepared.json OUT
# repeat all four commands into REPEAT, then:
python tools/open_evidence_sufficiency_audit.py DATA MODEL X125_RECEIPT X126_PREPARED OUT REPEAT
```

Next: integrate source availability, versioned memory, review queue and atomic release into a practical text-work loop. Use these outputs as development data rather than claiming another independent semantic evaluation.
