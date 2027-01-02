# X678: frozen bridge review versus publisher answers

**Mechanical gate PASS; no comparative adoption or entailment claim.**
The [protocol](../../docs/qasc-bridge-grading.md) and evaluator were
published in commit 0454ad854597da385d346a0c2f146a51d72c7dcb before
retrieving the twelve qualification labels.

| Proposal | Publisher-correct | Publisher-wrong | Hold |
|---|---:|---:|---:|
| Frozen two-fact bridge review | 5 | 0 | 7 |
| Unique literal match | 10 | 0 | 2 |

Four correct on both, one correct on bridge only, six on literal only,
one held by both. All five supported proposals match the publisher.
Four of the five insufficient-evidence holds and both single-fact holds
had publisher-correct literal proposals. The result illustrates why
publisher accuracy does not establish that both facts were necessary or
sufficient; the original evidence review is same-author and subject to
interpretation. The literal baseline leads on publisher accuracy, and
the bridge-only case is not a generalization or cost advantage.
No new model inference, policy selection, or reserve label retrieval.
An independent evidence reviewer remains pending.

Pinned decisions, source and option order validated; all six corruptions
rejected (changed decision bytes, boolean choice, duplicate ID, changed
option, invalid label, outside roster). Separate exact-text recount
agreed with indexed scoring. Two byte-identical replays consumed
8.080322 CPU seconds, 6.39276 wall seconds, 172596 KiB peak child RSS.
Four regressions and seven repository checks passed. No raw source
text or reserve labels in the artifact.

Replay:
```sh
python -m tools.x678_qasc_bridge_grade ../qasc ../sciq runs/X676-dev-001/manifest.json runs/X677-dev-001/decisions.json /tmp/x678-score.json
cmp /tmp/x678-score.json runs/X678-dev-001/score.json
python -m unittest tests.test_x678_qasc_bridge_grade
```

Next: preserve the reserve and seek externally authored relation
certificates or independently reviewed support labels before designing
a bridge-scoring router. Publisher answer agreement alone is inadequate.
