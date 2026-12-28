# Adversarial, read-only production code audits

User-provided [Marko Marinovic post, 2026-12-26](https://x.com/markomarinovic/status/2136861596882231364). The original X page was inaccessible to the search tool; [a secondary editorial summary](https://article.hmyy.org/guide/2993) links to the exact same post and identifies its author, date and six audit themes. This is a limited secondary-source review, not a direct transcription or an independently evaluated method.

## Application to the verified compound AI runtime

The useful pattern is independent discovery and disconfirmation before implementation. The following is our audit matrix, not the author's prompts.

| Fault family | Question for a read-only reviewer | Independent evidence required |
|---|---|---|
| Implicit lifecycle | Which combinations of state fields encode impossible or ambiguous task/attempt/receipt states? | Trace from initial state, transition preconditions, exact invariant and a reachable counterexample. |
| Retry and overlap | Can two workers act on stale authority or charge one job twice? | Ordered interleaving, atomicity boundary, independently checked duplicate/conflicting receipt outcome. |
| Partial multi-system changes | Can a crash leave a remote effect committed but local state unknown? | Durable markers and observed crash/restart trace; evidence of effect distinct from intent. |
| Mixed revisions and rollback | Can an old worker accept a new schema or replay a superseded approval? | Compatibility matrix, schema/authority revision binding, migration and rollback trace. |
| Silent workflow failure | Can the user see completion while a required effect or output remains missing? | End-to-end acceptance independently derived from the task, not a success flag. |
| Conflicting records | Can different stores yield incompatible answers or incompatible actions? | Source-of-truth declaration, versioned evidence, stale/corrupt-input witnesses and fail-closed behavior. |

Each finding should state the pinned revision, file/line anchors, conditions, observable outcome, suspected invariant, minimal reproducible test outline, severity and uncertainty. Reject generic advice with no concrete path. An independent review should actively look for a disproof (e.g. an existing transaction constraint, unreachable path or scope guard), not merely agree with the discoverer. An unresolved finding is not yet a bug, and a reviewer failing to disprove it does not certify it. No edits during discovery; do not run unreviewed code against production or use real external effects. Preserve disagreements. Only then make a bounded change with a regression test that fails on the old behavior.

## Existing evidence and proposed evaluation

The lab already has building blocks: [fenced provider transitions](formal-provider-fence.md), [actual lock contention and crash tests](provider-lock-crash.md), [shared resource cap](verified-runtime-shared-cap.md), and [opaque provider reconciliation](verified-runtime-opaque-provider.md). The latter's X415 tests demonstrate that an unknown result can be indistinguishable between a crash before an effect and a crash after it. This makes the third audit family particularly important.

A future preregistered comparison should use a frozen synthetic repository and known seeded faults across these six families plus clean counterexamples. Compare a single generic reviewer, a targeted read-only reviewer, and targeted discovery with independent disconfirmation and executable witness verification at matched token/CPU budget. Score recalled real faults, false positives, duplicates, valid witnesses, false dismissals, and total review cost per independently accepted finding. Keep the evaluator's hidden fault set inaccessible to both reviewers and prevent tests/candidate edits from modifying evaluation criteria. A second agent has value only if this improves valid discovery or lowers false positives at acceptable cost. The suggested audit workflow is not itself proof and has not yet been benchmarked here.
