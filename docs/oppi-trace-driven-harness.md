# Oppi: trajectory-driven harness optimization

Reviewed 2027-01-01. [Release report](https://huggingface.co/blog/harness-hub/introducing-oppi-a-pi-plugin-optimized-for-the-har), [pinned implementation](https://github.com/huggingface/oppi/blob/75244224628a5881d79fd652ff1b0133a7308c80/extension/oppi.ts), Apache-2.0. No installation or code execution performed.

## Evidence and limits

Harness Hub reports analysis of 150,000+ traces (~2.4 TB). Replacing Pi's four tool adapters and prompt (not the models) raised aggregate resolution from 50.4% to 53.6%. Inkling-2-Mini at max effort moved 43.8% to 47.7%; Flint default fell 25.5% to 24.7%. Fixed prompt/schema overhead reportedly dropped from about 1,480 to 820 tokens per call, but per-trial spending rose 2–36% for four model families and fell 27% for Flint. For Inkling the relative success lift is ~8.9%; the cost per solved task only improves if its corresponding per-trial cost rises less than that. No claim of universal cost reduction. Authors chose changes using trajectories from the scored tasks, so results are not held-out evidence.

## Mechanisms and safety boundary

Inspection of the 465-line pinned TypeScript extension confirms alias normalization, explicit missing-argument errors, reported edit diffs, path-labeled image output, bounded displayed output, full log snapshot, process timeout and session-aware environment. These are independent adapter interventions. Do not adopt unrestricted background persistence or the harness's unattended prompt verbatim: managed work must have explicit scope, quotas, expiry, and cleanup. The implementation allocates a buffer for the current complete log before truncation; display limits are not memory/storage limits. Alias conflicts prefer canonical keys silently; our typed input should reject inconsistent values. The tool adapter does not establish authorization or a verified publication receipt.

## Proposed internal test

Use failure traces first, cluster by fixable issue, freeze source/task-family disjoint holdouts. Compare one adapter at a time against the current worker with identical model, tool scope, budget, and independent grader: (1) concise typed tool schema and strict alias conflict handling; (2) explicit failure with actionable valid parameters; (3) revision-bound edit diff/receipt; (4) bounded head/tail log previews with caps on actual captured bytes; (5) explicit managed job ownership and cleanup. Capture wrong calls, retries, repeated reads, timeout/recovery outcomes, token and CPU costs and accepted correct tasks. Preserve stale-revision, permission, resource and cancellation gates. Only adopt improvements surviving independent held-out scoring at comparable cost. No raw benchmark trajectories should be used as training or test material without source isolation and provenance review.
