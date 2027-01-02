# X669: fresh SciQ structural veto transfer

**Gate not met: no baseline error exposure.** This is an inconclusive
error-detection result, not proof the literal rule or veto is reliable.
The combined rule also rejects 12 correct baseline proposals.

| Diagnostic arm | Correct | Wrong | Hold |
|---|---:|---:|---:|
| Hold all | 0 | 0 | 809 |
| Exact literal | 686 | 0 | 123 |
| Expanded-match veto | 678 | 0 | 131 |
| Question-echo veto | 682 | 0 | 127 |
| Combined | 674 | 0 | 135 |

The combined check retains 674/686 = 98.25% of correct baseline
proposals; expanded-only veto rejects eight, echo-only four, no overlap.
The frozen gate required at least one observed baseline error, so
qualification fails even though zero wrong proposals were observed.
The four known X667 development errors are vetoed (development only);
the X668 closed reserve was not used to develop or select the checks.

Pinned validation bytes match the publisher revision's LFS SHA-256.
143 of its 1000 rows were invalid under the unchanged X664 filters;
no normalized question/support overlaps with the entire prior test
file or internal duplicates. 857 admitted, 809 scored and 48
hash-ordered reserve cases still ungraded. Exact replay, separately
coded sliding-sequence decisions across all 857, and independent
algorithmic scoring agree. Same author, not an independent evaluator.
Eight focused regressions pass.

Five paired alternating-order decision passes on cached input fields:
median baseline CPU 0.020027 s, combined 0.044001 s
(2.20x), or 29.19 and
65.28 microseconds per correct proposal.
Median wall 0.020283 and 0.044589 s. This excludes
source decoding, filtering, model inference and downstream verification;
shared preparation CPU 2.152 s and grading/recount
1.988 s. No measured power or model calls.

Protocol and implementation frozen at d427d580650cf6d1a4848dc8174ab69a2f105e4e;
manifest and paired timings committed at
a5d3d2d383c12944baf52198fbd6c650f2f21d8c before diagnostic labels compared.

Reproduce with pinned test/validation sources in [protocol](../../docs/sciq-structural-veto.md):
`python -m tools.x669_sciq_veto prepare TEST VALIDATION RUN` then
`python -m tools.x669_sciq_veto score TEST VALIDATION RUN`.
No labels from the 48-row reserve were compared. Retain the frozen guard
unchanged for another, larger disjoint diagnostic population (publisher
train split is a possible source, not a clean model-pretraining holdout).
Require actual error exposure before claiming protection; do not spend
model compute on this unqualified route solely because the observed
wrong count is zero.
