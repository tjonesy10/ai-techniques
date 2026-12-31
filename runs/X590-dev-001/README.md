# X590: Original-study qualification fails the causal benchmark admission gate

[Frozen protocol](../../docs/causal-study-qualification.md), preregistration 7e3788ae47ddc7aa65ecadd8d3f2bf9e4df80974. Use only the eight qualification components from [X589](../X589-dev-001/README.md). Pinned catalog SHA256 30fca39b06c40af9f3c76d8415208470151729400e36fc78f320862c403fd9b9. Only qualification question text and path digests were inspected; no identification references, gold effects, underlying observations or estimator scripts read, and no reserve questions inspected.

## Source findings

Seven of eight original publication groups yielded at least abstract/excerpt access, two yielded detailed methods. Five archive metadata requests to Harvard Dataverse returned HTTP 403; this is an access failure in this environment, not evidence of prohibition or absent archives. The remaining three archive identities are not established. Source rights must be explicit and apply to original data, not merely article or benchmark software. No dataset file downloaded. The review below is a single researcher's provisional source assessment; the independent checker validates the receipts, not the factual or legal interpretation.

- Clarke, row 7: [publication](https://onlinelibrary.wiley.com/doi/10.1111/ajps.12504). Original membership/donor research does not establish the exact time comparison or nonjoining sample.
- Eckhouse, rows 14–15: [publication](https://onlinelibrary.wiley.com/doi/10.1111/ajps.12661). Reported arrests are not automatically the question's ratio of arrests. Exact denominator and cohorts unresolved.
- Grumbach, rows 22–23: [publication](https://www.cambridge.org/core/journals/american-political-science-review/article/laboratories-of-democratic-backsliding/0742F08306EFDD8612539F089853E4FE), data section and empirical strategy. State-year panel and alternate estimators established; question's comparison can encompass always-treated or switchback states. Exact index, weighting and comparison scope unresolved.
- Paglayan, rows 47–48: [publication](https://www.cambridge.org/core/journals/american-political-science-review/article/education-or-indoctrination-the-violent-origins-of-public-school-systems-in-an-era-of-statebuilding/C72BC036898996925583051B4430F1BF), event study and Figure 1. Paper uses changing controls; the question instead names an endpoint for the no-war comparison. Scalar versus trajectory and fixed versus changing controls are not interchangeable.
- McClendon, row 77: [publication](https://onlinelibrary.wiley.com/doi/10.1111/ajps.12076). The randomized email variant and reading measure need exact instrument and compliance coding. Opening and closely reading cannot be presumed equivalent.
- Rueda, row 80: [publication](https://onlinelibrary.wiley.com/doi/10.1111/ajps.12260). Institutional variation is a lead for the IV, not proof of the instrument's precise definition, scale or exclusion restriction. Third-party survey and administrative data rights require separate evidence.
- Broockman/Ryan, row 87: [publication](https://onlinelibrary.wiley.com/doi/10.1111/ajps.12228). Running-variable sign must be defined relative to respondent party, with exact sample and electoral years.
- Schickler/Pearson/Feinstein, rows 116–119: [DOI](https://doi.org/10.1017/s0022381610000095). Prior registry identity verified; original methods unavailable in this review. No assumed district exclusions, representative outcome coding or data rights.

The [review receipt](review.json) records each typed candidate, its missing details, source locator and hold reason. [Archive access attempts](archive-attempts.json) distinguish failed access from rights. [Projected hashes](projection.json) contain no source questions or answer fields.

## Result

0/14 complete source-confirmed scope, 0/14 exact dataset identity, 0/8 groups explicit original-data rights; 0/14 row and 0/8 group admissions. The registered 10/14 and 6/8 gate fails. No benchmark scoring, no opening the reserve, no lowering the quota. Five archive access failures do not settle rights. No inference or power measurements.

The structural receipt audit validates the 14 fixed rows and eight groups against X588/X589, rejects all eight deliberate mutations (reserve row, cross-group DOI, missing target, false release, false rights, false identity, group substitution, empty contrast), and reproduces identical projection and audit bytes. Two targeted tests pass. This is an independent implementation of receipt checks, not an independent human audit of study semantics.

## Reproduction

```
python tools/x590_qualify.py CATALOG.csv runs/X588-dev-001/manifest.json runs/X589-dev-001/manifest.json
python tools/audit_x590.py runs/X588-dev-001/manifest.json runs/X589-dev-001/manifest.json runs/X590-dev-001/projection.json runs/X590-dev-001/review.json
python -m unittest discover -s tests -p test_x590_qualification.py -v
```

Catalog revision is pinned in X588. Projection SHA256 6935af603f3aceec64fe1ccea2afc162a06418cad07cf5b0be63249d3a7c8383; review a309108c83841d31cb5728549fbd85e26d2c76a4a199c8d4977501f297440a4a.

Next: stop expanding this blocked benchmark. Choose a separately authored and explicitly licensed causal query source with documented randomized assignment or exact structural mechanism, then check task identity and effects independently. Prefer a small verifiable qualification set over another layer of catalog metadata. Keep the current reserve untouched.
