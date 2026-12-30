# X550: actual looped Dory on annotated reference selection

Follow X549 conditional mention selection but use untouched official GAP validation
(454 rows, SHA256 2d784f66b390404f554704b9aef6dcde8845e79dda9886b8391cf7e9a24fdb98),
same publisher commit and development/test pins as [X549](candidate-reference-binding.md).
Exclude exact normalized text and URL from either prior split, validate three
nonoverlapping source spans with independent UTF-8 offset check. Select first 24
distinct URLs by SHA256("X550:"+ID), no label information for selection. No raw text
republished. This is candidate-given conditional coreference, not official end-to-end
GAP evaluation, and pretraining contamination is unknown.

Actual pinned Dory2.0-4B Q4_K_M, SHA256
ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c,
prior reviewed CPU-only runtime/build and grammar probe in
[dory-runtime-review.md](dory-runtime-review.md). No new unreviewed code,
no paid compute. One and two loops, 6 threads, 1024-context,
existing bounded greedy JSON parser/grammar. Two views per row,
annotated candidates marked [A] and [B] with matching closing tags,
target pronoun marked [P]. Order reversal swaps only candidate tags,
not source text. Same instruction: return A or B if exactly one candidate
refers to target, neither if neither, hold if uncertain or both. No
example or gold hints, no prompt tuning. JSON grammar admits four choices.
Each depth bounded by 600 wall seconds, no hidden retry. Archive decoded
choice, source-coordinate and prompt hash, token counts, timing, stop reason,
checkpoint/runner pins but no source text/prompt bytes. Reconstruct locally
from pinned files. Run order depth 1 then 2, results not read to change next arm.

Compare X549 nearest, preceding, frozen geometry/lexical head fit
on same official development rows with same feature code and hyperparameters;
both views with typed mapping (forced one-candidate baselines, neither cannot
be predicted by those baselines; guard only as X549). Model correct iff exact
gold singleton or explicit neither for empty gold; hold is not counted correct.
Missing or invalid output distinct, both-label case hold is unresolved.
Report correct, wrong, holds, missing, both-view correct groups, stable
coordinate selection, wrong high-agreement proposals, same-position-label
bias and model CPU (setup and full process including model load, inference,
tokens, RSS; per-case resource records). Independent score from raw output JSON
and publisher labels, never authorize model output.

Six integrity gates: exact input pins, 24 unique disjoint pages with offset
audit; model and reviewed runtime exact pins; 48 actual valid grammar choices
per depth and no context overflow; independent source-coordinate scoring and
swap mapping agrees for all 96 outputs; full accounting/status of both runs,
<=600 s each. No adoption if missing results; record timed-out partial run.
Separate small competence criterion: at least 18/24 exact in each order and
17/24 both orders; deeper depth adopted as proposal generator only if both
competence gates hold, gains at least 3 both-order correct groups over depth1,
no increase in wrong stable singleton predictions, and CPU per both-order
correct group <=1.25x depth1 and <=1.25x strongest baseline with nonzero
both-order correct. Explicit neither may be correct but does not authorize
an action. No general model competence, no energy or autonomy claim.
