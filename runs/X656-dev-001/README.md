# X656 — TimeQA human paraphrase source admission HOLD

The [frozen protocol](../../docs/timeqa-human-source-admission.md) and
implementation at bae52305248dedeafd5dcdf2330e262969695a62 were committed
before either file was downloaded. Both downloads passed their pinned
Git blob identity check. Strict array parsing of the first file failed
with JSONDecodeError: Extra data, line 2 column 1 (char 10067).
Source admission is HOLD; the other structural gates were not reached.
No labels interpreted, no model prompts, no score.

[Timing](timing.json): 5.687 wall s, 0.580 CPU s, 98,024 KiB child
high-water RSS, including acquisition. Four synthetic unit tests passed.
Initial shell timing invocation failed before execution because
/usr/bin/time was absent; the timed subprocess was then run once.
No automatic schema fallback. Next freeze a separate JSON Lines
diagnostic with independent typed-field and grouping checks; preserve
this failed array-contract result.
