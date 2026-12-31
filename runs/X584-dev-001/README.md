# X584: durable acquisition of decision-relevant causal evidence

[Preregistered protocol](../../docs/durable-causal-evidence.md) was published in 708ae5839c5a4cc2b2cd240d187648653846d5e7; implementation and analytical auditor frozen in 588c7891fc40b54a35e016c342031401f7fbca5d before execution.

| Arm | Correct determinate | HOLD | Read-only diagnostics | CPU s | Wall s |
|---|---:|---:|---:|---:|---:|
| Decision-directed | 832 | 608 | 1,216 | 0.8623 | 0.8757 |
| Fixed ordered | 832 | 608 | 1,472 | 0.9147 | 0.9289 |

Both arms reach the complete-authorized-evidence reference (832 determinate), no false determinate releases in this catalog. Active reduces diagnostic reads 17.39%; measured CPU per correct release 1.036 ms vs 1.099 ms (5.73% lower on one run). No claim of reproducible timing benefit yet; a short single fixed-order run is susceptible to order and scheduling effects. Always HOLD answers none of the determinate decisions; the omniscient true-world oracle is not an admissible policy on ambiguous cases. Both arms have 1,440 decision views, representing 720 tasks and two revisions per task; views share mechanisms and are not independent statistical samples.

Independent analytical check of all 2,880 decision traces uses exact probability formula on 128-denominator scale, verifies every selected query, authenticated receipt, revision and posterior compatible set. Six recorded integrity gates pass, and the frozen development efficiency gate passes. All six runtime mutation controls are rejected or held; these control booleans were produced by the runtime test itself (not a second independent adversarial execution). Twelve actual forked children exit 73 between insertion and commit, no evidence visible before retry, exactly one row after two retries. Duplicate receipts are idempotent. No failure in the measured cohort. An initial wrapper invocation failed because /usr/bin/time was absent; no experiment started until the subsequent bounded invocation.

This is a typed synthetic source, not real-world causal discovery. A trusted complete catalog, exact interventional distributions, verified source and current permissions are assumed. HMAC is a public fixture key, not a security boundary; an adversary with source-signing authority or an outside-family mechanism may invalidate the inference. The SQLite publication code checks revision binding, not arbitrary record semantics: release decisions are independently audited offline, not claimed as proof of a hardened multi-writer execution fence. No model inference, training, external actions, or energy measurement. Use the result as a narrowly promising acquisition policy; next test counterbalanced timing and noisy/missing diagnostics, plus explicit outside-catalog witnesses and independent pre-release validation. Distinguish decision-relevant questions from general information gain.

## Reproduce

    python -m tools.x584_causal_evidence --output /tmp/x584-receipts.json
    python -m tools.audit_x584 --input /tmp/x584-receipts.json --output /tmp/x584-audit.json
    python -m unittest discover -s tests -p test_x584_causal_evidence.py -v

[Raw receipts](receipts.json) · [Independent audit](audit.json). The CPU timer includes worker construction, source simulation, both consensus and revision checks, receipt validation, transactional state and publication; excludes audit (0.0800s), distinct fault-control processes, and interpreter startup. No external or paid compute was used.

All seven repository validators and both focused tests passed. The full suite in the available environment attempted 719 tests: 708 passed, six skipped, five import errors in existing X202/X204/X205/X206/X207 tests due to absent onnxruntime/tokenizers. Dependency installation was denied by automated review because the repository prohibits execution of unreviewed third-party code; no alternate installation attempted. Recommend a reviewed, pinned dependency environment or existing vetted CI runner for full-suite verification, not bypassing the review. The X584 implementation itself requires only the standard library.
