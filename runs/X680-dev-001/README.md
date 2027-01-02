# X680: numeric-label eQASC source replay

**PASS source identity only.** The [protocol](../../docs/eqasc-numeric-replay.md)
and adapter were frozen at 4d3403702cbaa24626b91f3b9dff6e110c98153e.
The original X679 failure remains intact. Both pinned local copies
agree. All 926 IDs match; all 12 selected source questions, answer
options, targets and unordered evidence pairs match exactly, not just
after normalization.

However, only **four retrieved candidate chain records across three
distinct questions** exactly match the publisher evidence pair. All
four have non-null crowd annotation metadata; one question contains
two records. The other nine questions lack an exact retrieved pair.
No annotation values were inspected. Gold-chain defaults are not
independent judgments, and metadata presence alone provides no
evidence of semantic support. No reserve content, model generation,
network transfer or raw source text was used for this replay.

Two byte-identical audits, 14.083 process CPU seconds total,
12.419 wall seconds and 401,920 KiB maximum child RSS (excluding
the earlier acquisition). Six focused tests and six X679 regressions
passed; seven repository checks passed. This does not qualify the
question-level bridge gate or establish generalization.

Reproduce:
```sh
python -m unittest tests.test_x680_eqasc_numeric tests.test_x679_eqasc_source
python -m tools.x680_eqasc_numeric ../qasc ../sciq runs/X676-dev-001/manifest.json runs/X678-dev-001/score.json ../eqasc/dev-1.json ../eqasc/dev-2.json /tmp/x680-audit.json
cmp /tmp/x680-audit.json runs/X680-dev-001/audit.json
```

Next: separate preregistration for the four exactly matching annotation
records, preserving duplicate-chain dependence and raw crowd
judgments versus author-default labels. If actual independent
judgments are absent or coverage is inadequate, qualify a separate
disjoint chain-classification workload instead; do not tune or inspect
reserved question contents. Archive license scope still unverified.
