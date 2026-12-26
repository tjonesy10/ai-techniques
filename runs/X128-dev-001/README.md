# X128: integrated local evidence-review board

**Decision:** preserve the executable local authority and use calibrated model proposals to prioritize scarce simulated review, never to authorize a fact. The model-ranked board delivered 142 correct source-relative publications for 156 reviews, versus 116 for the hash queue (+22.4%); both had zero incorrect publications under the perfect annotation-oracle assumption. This is a *development replay*, not held-out model evaluation, a human study or a production-ready system.

[Protocol](../../docs/evidence-review-board-protocol.md) · [Registration](preregistration.json) · [Independent summary](summary.json) · [Runtime](../../runtime/evidence_board.py) · [Audit erratum](../../docs/evidence-review-board-audit-erratum.md).

## Results and boundaries

311 X127 genuine text groups, two synthetic workflow stages (622 source/goal scopes): 471 verified, 151 unavailable, including 158 initially missing/corrupt and then recovered locally. 151 requests in each authority policy, exactly one per unavailable scope despite duplicate attempts. Model judgment is evidence-relative and source annotations supply the perfect simulated reviewer; no live requests, actual human labeling or wall power.

| Policy | Stage 1 correct | Stage 2 current correct | Historical correct total | Wrong historical | Reviews |
|---|---:|---:|---:|---:|---:|
| Force decisive FP32 predictions on available source (unsafe) | 96 | 85 | 181 | 77 (including 36 actual NEI) | 0 |
| Hash-ranked review | 57 | 59 | 116 | 0 | 156 |
| Calibration-ranked review | 75 | 67 | 142 | 0 | 156 |

The forced model made 258 decisive publications, 181 correct. This comparison accounts for review budget; do not treat simulated annotation review as free, universal or perfect in real use. Hash/random and ranked each reviewed 79 then 77 available cases. Ranking estimated how likely a reviewed item was to yield a decisive reviewed verdict, using only X127 calibration labels, not whether the unreviewed model verdict was correct. In both stages the rank queue yielded more decisive outcomes. It triaged fewer NEI cases (14 vs 40), which could be undesirable if identifying insufficiency is itself valuable. Current final rank state: 67 published, 10 reviewed insufficient, 155 unreviewed, 79 unavailable; historical publications remain in receipts and are not presented as current.

## Durable effects and independent verification

- Per policy 622 attempted stale new review/publication operations all blocked, two exhausted-budget attempts rejected, two event-ID content collisions rejected. Exact replay of historic receipts did not publish anything new.
- 8,066 event attempts compared against independent pure in-memory reducer; all state, receipts, source prerequisites, selected reviews and actual SQLite tables independently verified; 6 corruptions rejected.
- Twelve actual local child process exits, before/after commit for review and publish, all recovered with exactly one intended effect and appropriate single review charge. No OS/power-loss/distributed effect guarantee.
- Candidates 2.254s wall / 1.718s parent CPU / 37,676KiB peak parent RSS, repeat 2.825s / 2.324s / 38,192KiB. Child process CPU/RSS not included in parent counters; elapsed inclusive. Hash/rank policy DBs 1,122,304 and 1,126,400 bytes; policy wall .800/.797s. No NLI runtime or human review cost here (X127 prior outputs). Independent audit .467s/47,204KiB. Exact deterministic receipt repeat.
- All six registered gates pass, 126 repository tests pass. The initial audit-only error counted cached receipt acknowledgments as fresh requests; corrected tally, candidate outputs untouched.
- SHA-256 of deterministic receipt: `fe151d97cea3d5a8d1626487924a7b80bd0fb86eab6d4ef080495ca653b81ee2`.

The board's trusted calling interface takes per-source checksums and trusted review judgments. It separates model and review, but does not authenticate reviewers, retrieve arbitrary sources, store original raw text, manage remote effects or offer a public endpoint. Its budget is a count of local review authorizations, not real human work or money.

## Reproduce

Regenerate the exact local X127 prepared/score receipts as described in [X127](../X127-heldout-001/README.md). Use fresh output folders:

```sh
python tools/evidence_review_board.py run PREPARED SCORES OUT
python tools/evidence_review_board.py run PREPARED SCORES REPEAT
python tools/evidence_review_board_audit.py PREPARED SCORES OUT REPEAT
python -m unittest discover -s tests -q
```

Next: review value must also account for dangerous/important unresolved cases, review error and actual asynchronous reviewer delay. Verify with new source samples or real user review rather than improving this retrospective cohort in place.
