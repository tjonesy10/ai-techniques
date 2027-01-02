# X674: QASC evidence and recurrent-depth qualification

Use only the 12 X672 qualification rows re-admitted unchanged by X673.
Never score the 48 reserve rows or use combinedfact. Freeze and verify
both-facts and question-only prompts in both canonical and reversed
choice order. Eight labels A–H; one and two Dory Q4_K_M loops on the
pinned runtime and checkpoint from X668. 48 forwards per depth, 96 total.
Six CPU threads, 1024 context, no generation beyond one greedy token
and restricted label selection from the same logits. Precheck all
lengths and one-token label alternatives. Retain raw token hex, label,
eight maxima, normalization, timing, process exit and peak RSS; source
text remains local. No retries or exclusions after inference starts.

Compare hold-all, literal, and order-consistent model calls for each
condition/depth. No agreement means hold. Freeze raw predictions and
receipt hashes in a separate commit before reading publisher answerKey
for exactly 12 qualification IDs. Canonical answer index derived from
publisher label and choice text. Recount independently in code, same
author. Report correct/wrong/hold, evidence gains and damaged answers,
CPU/wall/load and peak RSS. Gate for either depth: both-facts >=10/12
correct, zero wrong, at least two additional correct versus none and
no added wrong or lost correct. Prefer second loop only if both-facts
correct improves without adding wrong and shared-preparation-plus-
process CPU per correct is no greater than one loop; otherwise retain
cheaper depth or hold. No operational release. Gold supporting facts are
answer-conditioned; deletion is not proof of causal dependence or
evidence sufficiency. No power inference.

Budget: setup 1200 wall seconds; per depth 600 wall and 3600 CPU
seconds; no paid compute. Preserve incomplete arms and record failure if
pin, precheck, receipt, or completion gates fail. No assessment access.
