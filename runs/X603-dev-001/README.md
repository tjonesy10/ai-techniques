# X603: fresh ATE cohort admission

[Protocol](../../docs/causalds-ate-cohort-selection.md) and selector frozen before acquisition at 9a76511c2a7f595d462cbb5d254eaaa97cefd699. Pinned four existing manifests; independently rederived X591 membership from upstream immutable tree and verified exam blob. From 32 remaining unassigned singleton scenes, there were exactly four public symbolic JSON ATE identification tasks of the specified types. All four selected in the preregistered order.

| Task subtype | Eligible and selected |
|---|---:|
| Method label | 0 |
| Count of valid adjustment sets | 1 |
| All minimum adjustment sets | 3 |

All six preregistered admission gates passed (four to six scenes, at least two subtypes). No method-label task exists in the eligible remainder; do not invent a fifth case or silently change split. No claims about method-priority transfer. Nine invalid selection/receipt mutations rejected, three post-measurement regression tests; byte-identical replay. Acquisition and audit 4.852 wall s / 0.217 CPU s. Whole public exam payload transported as in earlier slices; selection code only reads metadata, no separate story/schema, labels or tables, no inference or paid compute. No answer accuracy measured.

Next: on the frozen four scenes (000372, 000741, 000202, 000511), acquire pinned public story/schema/tasks, match the exact exam contracts, and freeze source-only typed hypotheses and X601 dispatcher outputs before reference access. Independently grade count and minimum-cardinality set responses. Preserve unsupported HOLD; no empirical method-priority claim on this cohort.

## Reproduce

    python -m tools.x603_select /tmp/x603-refs > /tmp/x603-selection.json
    cmp /tmp/x603-selection.json runs/X603-dev-001/selection.json
    python -m unittest discover -s tests -p test_x603_select.py

[Selection and receipt](selection.json).
