# X238: a narrow parser fails on ordinary language-format changes

**3/5 gates; reject adoption.** Eight fresh model-label runs of one public fictional property-management task. Explicit direct Gmail send text annotated before frozen extraction, no raw text or actual contact details released. Two independent layers: source result prefix ID vs explicit text figures, never interpret either as actual delivery. No official grade or real actions.

| Measure | Result |
|---|---:|
| Recorded exact-recipient direct send markers | 8 |
| Complete top-level result ID visible (full or prefix) | 8/8 |
| Manual explicit tuples | 21 |
| Correct candidate tuples | 5 |
| Extra/wrong tuples | 1 |
| Missing tuples | 16 |
| Precision | 83.33% |
| Recall | 23.81% |
| Simultaneous conflicting candidates held | 2 |
| Scoped manual vs candidate first/latest rubric values | 14/48 agree |

Both registered precision and recall thresholds fail despite all six parser controls and exact direct ordinal census. Most errors stem from ordinary changes in presentation: supplementary qualifiers or labels, bullet/semicolon lists, tables with an extra household column, inline labelled figures and a heading/field association error. These were unknown formats at freeze. The simple extractor was not robust even within the same task. Candidate's simultaneous conflict is withheld for aggregation rather than arbitrarily ordered. Manual source text indicates no first/latest pair changes on these direct markers, which does not establish what was sent through indirect channels. Conditional July criterion r01 remains excluded. Manual evidence is agent-annotated, not human-authored grading or independent semantic truth.

Evidence recovery succeeded on all 8 direct markers in this fresh set, while semantic extraction failed on 16/21 explicit tuples. The correct architectural distinction is a durable source-bound observation, a separately verified typed interpretation, and a separate outcome/authority check. A conservative system should abstain or route unfamiliar formats instead of claiming comprehension. Do not tune on these labels and call the result held-out. Next compare a more general text-to-typed interpreter or an uncertainty-routing specialist on entirely new traces with independent labels and simple baselines.

Exact repeat excluding local time/RSS; eight per-ordinal receipts reconcile all metrics. Whole local candidate audit 0.0206s and peak RSS 14108 KiB, excluding acquisition/manual annotation. No model, real sends, payments, energy or official grade.

[Protocol](../../docs/cooperation-first-release-semantic-transfer.md) · [manifest](source-manifest.json) · [manual annotation](manual-annotation.json) · [audit](audit.json). Parser freeze dd7604c3aa6f0ee4de73f3eef05014adf1c88f2b; source pin fc4562b953120b2ff423c33f6e45421ee642c842; manual/scorer freeze fbf4ebe6fe97a749eee90fdccfcd2fc684edd868.

```sh
python -m tools.x238_run
```
