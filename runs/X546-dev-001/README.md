# X546: explicit text observations on a new conversation source

[Protocol](../../docs/dialogue-text-receipt-integration.md) frozen at
`b566febe9733712a700dd209a7e7c668a16f0a32`, before scoring.
QuAC author train v0.2, distinct from earlier validation experiments, with
publisher-annotated character offsets. This is a selected development
integration slice: not independent human adjudication or a pristine
model holdout.

The full screen of 11,567 contexts/83,568 questions found 69,109 exact
positive source mappings and 14,459 explicit no-answer sentinels. No
malformed or ambiguous coordinates met the screen's rejection categories
in this file; training authors' alternative and original annotations
can be the same observation. Select 24 page titles with both positive
and negative later turns (85 positive and 33 negative turns). Use no model.

All six gates pass per replay:

- 170 exact text observation receipts, with current signed address, source
  revision, grant epoch and raw character span reproduced independently.
- 85 old receipts hold after an explicitly authored offset shift despite
  unchanged content; 85 equal-text decoys in the new revision and two
  naturally occurring identical alternate spans in the original hold.
  Equality of text alone would accept all these wrong coordinates.
- 66 copied sibling forgery attempts for no-answer turns hold even
  though the tasks have a grant: no signed span contract exists.
- 510 altered receipts hold; 24 revoked-and-restored grants still hold,
  while all 61 unaffected siblings remain current.
- 24 actual precommit and 24 postcommit child exits recover; retry
  reuses exactly the current receipt.
- Reverse counts and digest match exactly. Parent CPU 1.069/1.035 s,
  elapsed 1.326/1.291 s; excludes selection and child CPU, no economy claim.

This implements a bounded Unicode text observation type rather than
encoding text in the numerical DAG. Runtime authentication is a local
fixture with a public test key, not a production security claim. The
runtime does not know whether a span answers the question; the publisher's
label and explicit rebase supply that meaning in this fixture. No-answer
means withholding a span contract, not proof of absence. Synthetic
inserted duplicate controls are not naturally occurring document drift.
Only aggregate counts/hashes are persisted.

**Next:** stop further oracle-span integration variants. Compare actual
source-only candidate acquisition at the paragraph/sentence shortlist level
on fresh document-disjoint conversations, not another naive all-history reader
comparison (X349 held only or regressed). Use the compact reader or Dory
when available, at matched source budget,
then connect checked proposals to the text and numerical worker without
treating confidence as authority. Measure accepted correctly sourced
work and escalation cost; do not train against this scored bank.

## Reproduce

```sh
curl -fL https://s3.amazonaws.com/my89public/quac/train_v0.2.json -o /tmp/quac-train.json
timeout 420 python3 -m tools.x546_dialogue_text_receipts /tmp/quac-train.json /tmp/x546-result.json
python3 -m unittest tests.test_source_text_receipts -v
```

[Machine-readable outcome](result.json).

Publication checks: 624 tests (623 passed, one skipped); 4,630 ledger records,
61 pinned resources; preregistration, generated findings/frontier/site,
Markdown links and whitespace checks passed.
