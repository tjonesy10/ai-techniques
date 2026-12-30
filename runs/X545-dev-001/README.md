# X545: exact annotated observation receipts under revision and revocation

Frozen at `13ffea618583e3f66eeb1a9a2568a3a576278a7f`; [protocol](../../docs/annotated-receipt-integration.md).
[X544](../X544-dev-001/README.md) could not score the dev cohort: neither dev
nor train publishes exact coordinate mappings. X545 is a new integration
test on previously scored X543 test_gold, not independent cohort transfer.

The conservative qualification admits 8,507 of 8,579 candidate addresses and
1,000 of 1,663 questions with complete numeric mappings; holds 663. Relative
to X543, two previously eligible questions now hold. Agreement and
parenthesis boundaries are syntactic safeguards, not semantic adjudication.

All six frozen gates pass in both traversal orders. The 24 selected
documents yield 284 exact unary observation receipts per replay (276 table,
eight prose); 142 prior receipts with identical numerical values are held
at new source revisions. All 56 equal-value substitutions from outside the
question's independently annotated address set compute exactly the same
number, but none publishes. Value-only equality would accept all 56.
All 852 independently mutated receipts hold, 24 revoked/restored grants
remain held, and 118 same-document sibling receipts remain current.
Each replay recovers 24 actual precommit and 24 postcommit process exits.
The forward/reverse digest matches exactly. Parent CPU 6.359/5.334 s;
elapsed 6.752/5.625 s; child CPU excluded, no speedup or energy claim.

This is a benchmark-issued observation contract: independent publisher
coordinates establish the target for the fixture, not real-world user
authority, complete question meaning, financial units, or answer correctness.
No model or novel semantic generalization is tested. The conservative
grammar deliberately loses some admitted evidence and does not prove
that remaining numerals are financial amounts. Next use a genuinely
different coordinate-labeled text corpus rather than further tune TAT-QA;
consider numeric answer spans in a pinned extractive QA benchmark.
Compare partial/missing coordinate coverage before model experiments.

## Reproduce

```sh
curl -fL https://raw.githubusercontent.com/NExTplusplus/TAT-QA/870accc41953dcde885aabeb963d94aabdc0fbc3/dataset_raw/tatqa_dataset_test_gold.json -o /tmp/tatqa-test.json
timeout 420 python3 -m tools.x545_annotated_receipts /tmp/tatqa-test.json /tmp/x545-result.json
python3 -m unittest tests.test_x544_qualified_observations -v
```

[Machine-readable outcome](result.json).

Publication verification: 622 tests (621 passed, one skipped); 4,627 corpus
records, 61 pinned resources, preregistration, regenerated findings/frontier/site,
Markdown links and whitespace checks passed.
