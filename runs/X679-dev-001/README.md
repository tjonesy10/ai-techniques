# X679: eQASC source acquisition

**HOLD: archive acquired and ID roster verified, but frozen parser
rejected the choice-label representation.** The
[protocol](../../docs/eqasc-source-admission.md) and parser were frozen
in be143190158efc98532aaed50b4f2a8dc6575b0a before downloading.

Both HTTP 200 downloads of the original author Drive dev file
1lllyoJLza2k5k8AlDVxJFHSl_pJRzFQb are exactly 43,165,604 bytes
(86,331,208 total), independently requested and with identical
SHA256 `515a34a92c4e69d54939d4b1c3c07fd17eb319d42b7cd0daf7fcfe81f372df8b`.
Strict JSON and exact set equality against 926 pinned original QASC
validation IDs passed before the first selected record failed with
`ValueError: choice shape`. The second planned parser replay was not
attempted because the first failed. No successful audit output was
produced.

A subsequent metadata-only diagnosis found all 12 selected records
have eight choices labeled strings 1–8 rather than A–H. The author
parser keys choices by the row's own answerKey. This is an adapter
assumption failure, not evidence of an invalid dataset. No crowd
annotation values inspected, no reserve content displayed or scored,
no model forwards. No license or exact chain correspondence admission.

Six synthetic tests pass but fail to exercise the numeric-label
encoding. Do not revise this frozen run. Next preregister the strict
numeric-label parser adapter as a separate source-admission replay,
retaining the original bytes and comparing the selected option text
and both evidence strings against the previously frozen score/source.
No assessment labels available to the proposer.

Reproduction (expected nonzero exit with frozen implementation):
```sh
python -m tools.x679_eqasc_source ../qasc ../sciq runs/X676-dev-001/manifest.json runs/X678-dev-001/score.json ../eqasc/dev-1.json ../eqasc/dev-2.json /tmp/x679-audit.json
python -m unittest tests.test_x679_eqasc_source
```

Only aggregate diagnostics and hashes committed, not the full source.
CPU/RSS for the failed invocation were not captured because the timing
wrapper aborted after the exception. Seven repository checks passed.
