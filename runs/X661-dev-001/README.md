# X661: compatible target census and alignment

[Protocol](../../docs/timeqa-compatible-targets.md), frozen at
db06b958427d031cccb47bf7fe6829c52ed8f0f5. All twelve source inputs and
every cited support sentence hash verified. Eleven rows are structurally
compatible; one contains an empty-normalized member (a candidate row),
held without inspecting its other answers. Five complete target sets
match the frozen candidates, one candidate differs, and five prior
holds remain holds. All twelve target occurrences on compatible rows
lack the publisher offset field. No verified character offsets;
the evaluator's source confirms offsets are training-only. This is not
a failure of every answer or an estimate of benchmark quality: the
panel is small and deliberately selected for development.
No candidate edits or replacements, no reserve labels or model inference.

Two exact replays took 2.607 CPU s total, 2.609 wall s, 174056 KiB peak
child RSS. Four new and eight prior regressions pass. The hash-only
[alignment receipt](alignment.json) records all twelve dispositions.
Next audit Dory prompt lengths for the five aligned rows; preserve the
other seven as holds. Freeze a simple temporal lexical baseline and
fixed one/two-loop actual inference, with candidate order controls and
resource accounting. This is only a qualification evaluation, not a
held-out performance claim.

    python3 -m tools.x661_timeqa_compatible /tmp/x656
    python3 -m unittest tests.test_x661_timeqa_compatible tests.test_x659_timeqa_blind -v
