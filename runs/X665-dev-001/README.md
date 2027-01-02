# X665: Unicode revision-compliance evaluator calibration

**Qualification passed (constructed development controls, no model run).** The
[preregistered protocol](../../docs/unicode-revision-evaluation.md) uses 16
different block ranges from two official Unicode editions. Neither smoke
range was selected. Six artifacts per contract, two contracts per range:
192 candidates, of which 48 are valid releases.

| Evaluator | Valid accepted | Invalid accepted | Valid held | Invalid held |
|---|---:|---:|---:|---:|
| Answer only | 48 | 96 | 0 | 48 |
| Answer plus genuine citation support | 48 | 8 | 0 | 136 |
| Answer, citation support, allowed edition | 48 | 0 | 0 | 144 |

All eight support-only false accepts are matching answers citing 16.0
when the request explicitly permits only 15.1. The contract scorer accepts
all 16 flexible requests' legitimate newer-edition artifacts, including
eight where the answer changes. It therefore did not win by holding all
results. The candidate balance is by design; none of these counts estimates
real-world failure prevalence or constitutes a new independent model score.
A known structured contract is not evidence that natural-language intent
has been resolved, nor that the citation caused the answer.

The independent dense-map parser and recipe-based recount checked all 576
decisions and selected groups; six focused regression tests passed.
Candidate artifacts were committed before score. Official source bytes are
not copied; derived block names are included with the [Unicode license](UNICODE-LICENSE.txt).
Source hashes identify retrieved files, not a cryptographic publisher signature.
CPU/wall times are in construction.json, scores.json and audit.json; microtimings
are descriptive only, source acquisition and human review costs unmeasured.
The audit consumes extra time for the independent dense-map representation.
No paid compute, power measurement, deployment or external effect.

Reproduce: download the two official Blocks.txt files to a local directory
under their edition names (15.1.0.txt and 16.0.0.txt), then:
```sh
python -m unittest tests.test_x665_unicode -v
python -m tools.x665_unicode construct SOURCE_DIR RUN_DIR
python -m tools.x665_unicode score SOURCE_DIR RUN_DIR
python -m tools.audit_x665 SOURCE_DIR RUN_DIR
```
Repository checks: build findings/frontier/site, corpus/resources/prereg/link
validation, all three derived artifact checks and git diff --check.
Next: assess real model decisions with independently curated request scope,
not oracle-authored candidates, and retain a distinct publisher family for
transfer. Separately resume X664 actual selective inference process timing.
