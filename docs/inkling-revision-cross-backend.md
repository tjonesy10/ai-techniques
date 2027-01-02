# X663: actual Inkling revision discrimination on the X655 development panel

Continuation of X655, not a new independently sampled task or a weight edit.
Use the exact committed 24 prompt views and contracts from X655 with the
pinned Inkling IQ1_S checkpoint and default recurrent settings (no override).
The attached workspace has sufficient disk for the pinned 7.76 GB model,
unlike /tmp; record actual restore or failure. Use the existing
x655_revision_probe.cpp unchanged, 6 CPU threads, 1024-token cap and
one constrained next-token prediction per view. The source panel is
already authored and independently scope-audited by X655; do not release
anything or infer actual request authority from the labels.

Measure correct revision/HOLD selection in both orders, exact per-view
accuracy, false non-HOLD and wrong equal-value scope. Compare same frozen
X655 historical Dory one/two-loop and lexical baselines descriptively;
not matched hardware-load measurements and not a causal model-architecture
effect. Report separate setup cost and peak RSS and model CPU per both-order
correct task. Require all 24 predictions and at least 9/12 both-order
correct (strictly better than lexical 8/12), zero wrong non-HOLD views for
qualification. No new held-out claim, tuning, calibration, retrials,
fresh source access, or weight changes. Raw logs and input digests
must agree; independent recount maps letter maxima to immutable options
and targets. Incomplete model load or any missing row is a retained
failure; no replacement. Maximum 600 wall and 3600 CPU seconds inference,
1200 wall seconds for pinned download; record complete restoration,
compile/link, and process measurements, unknown setup CPU separately.
No paid compute, power estimates or external effects.
