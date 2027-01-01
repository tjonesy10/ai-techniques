# Verification that makes agent output reviewable

The objective is more independently accepted work per unit of compute and human review, not more green checks. An agent must be able to show what it changed, which behavior was checked, and which uncertainties remain. Neither a model's confidence nor a fast check is merge authority.

## Source notes

[Ben Holmes, It's time to fix your agent's verification loop, Dec. 29, 2026](https://www.warp.dev/blog/fix-your-agent-verification-loop) reports a marketing-site reduction from 340 tests to 122 and 102 seconds to 17.5 seconds after removing brittle tests and replacing unrealistic mocks. This is Warp's own result, not a measured improvement in this repository or proof that fewer tests are safer. Its staged QA approach distinguishes a branch-local mocked environment from post-merge staging with real integration behavior. Both need explicit scope; passing one does not imply passing the other. It also describes sampled properties, finite-state sync checking and proof-carrying programs. The properties of individual language runtimes mentioned in the article are unverified here, so no migration recommendation follows.

[Warp Learn](https://www.warp.dev/learn) has a three-unit factory course: [setup](https://www.warp.dev/learn/build-a-self-improving-software-factory/getting-started), [backlog, specifications, review and alerts](https://www.warp.dev/learn/build-a-self-improving-software-factory/build-your-factory), and [measurement and improvement](https://www.warp.dev/learn/build-a-self-improving-software-factory/measure-and-improve). Its [verification and merge risk lesson](https://www.warp.dev/learn/build-a-self-improving-software-factory/add-verification-and-merge-risk) recommends real UI interactions with evidence and reviewing scope, impact, verification, rollback and detection. Its [scorers lesson](https://www.warp.dev/learn/build-a-self-improving-software-factory/measure-quality-with-scorers) and [feedback loop lesson](https://www.warp.dev/learn/build-a-self-improving-software-factory/close-the-self-improvement-loop) are follow-up resources for measuring factory behavior. No account created, course signup, third-party agent installed or production environment accessed.

## Operating design

| Moment | Required evidence | What it cannot establish |
|---|---|---|
| Before change | Approved behavioral intent, affected contracts, risk, baseline reproduction; freeze adjudication criteria before candidate generation | Completeness of requirements |
| Local iteration | Cheap deterministic checks and focused behavior regression, including the original failure when available | Unrelated coverage or final approval |
| Before merge | Independent test/replay against the exact candidate revision, full mandatory checks, explicit skipped/failed status, affected interface verification | Production behavior under unmodeled conditions |
| Critical concurrent or stateful changes | Property tests plus bounded state exploration; replay minimized counterexamples in executable implementation | All executions outside stated bounds or unmodeled transitions |
| Pure high-consequence logic | Lean proof over named specification/assumptions, code correspondence and trusted-component review | Correctness of unspecified requirements, compiler, DB, I/O or distant effects |
| Deployment | Isolated staging QA, external integration fixtures with synthetic/test data, monitoring and rollback/reconciliation plan | Proof that live traffic is safe or that reversing code undoes effects |

Use [TLA+ TLC](https://lamport.azurewebsites.net/tla/tools.html) for temporal and interleaving properties with recorded finite model scope, and [Lean](https://lean-lang.org/doc/reference/latest/) to check stated theorems over precise functions or abstract semantics. Neither proves an arbitrary implementation correct simply because a related model passes. Existing [X376 formal fencing model](../formal/X376/Fence.tla) and [Lean implementation specification](verified-compound-ai-spec.md) mean the next payoff is checking correspondence, drift, mutation rejection and failure recovery, not introducing another proof language.

Every evidence packet should identify: base and candidate commits; exact dirty snapshot identity if uncommitted; requirements and invariant IDs; independently governed verifier, acceptance revision and scope; commands, versions, inputs and reference digests; observed outcomes (pass/fail/hold/not run/timeout); intentional negative controls; runtime/compute/setup/review cost; known blind spots; and recommendation. An untrusted candidate must not be allowed to change its own acceptance rule or suppress a failed check. Reuse a receipt only after verifying all transitive dependencies, toolchain/environment, policy and revision. A merge fence must recheck at the actual publish boundary. A local timing report cannot certify any of those identities.

For UI work, visual QA records real paths and final state, with synthetic data and scoped test credentials; screenshots are evidence of appearance, not transaction correctness. Backend controls, external side effects and concurrent state require separately observable assertions. Never use live user records, payments, or production writes as fixtures without authorization. No actual release policy is changed here.

## First concrete step: measure the checks we already have

The current [checks workflow](../.github/workflows/checks.yml) installs pinned dependencies, runs seven structural/freshness checks and runs unittest discovery. The [Pages workflow](../.github/workflows/pages.yml) duplicates three freshness checks before artifact upload. These are different jobs; avoid removing either until an exact artifact and revision dependency analysis proves that a replacement run detects the same invalid cases. Prior factory feedback work is recorded [here](research-scans/2027-01-01-agent-factory-feedback.md).

The opt-in [local verification profiler](../tools/profile_verification.py) runs the same check commands after dependency installation, without modifying CI or tests. Run from repository root with:
```sh
python3 tools/profile_verification.py --structural-only
python3 tools/profile_verification.py
```
The first is a smoke check, the second adds full unittest discovery. It records process status and wall time, stops after a failure and marks later checks unrun. The report does not disclose captured test output, does not measure dependency setup or CI queue time, and never confers merge authority. Head and dirty flags are context only, not content-complete snapshot identities. Use the failed command directly to diagnose its output. The profiler is an observational tool, not a verification-cache or proof checker.

Local check of the implementation on the working tree based on 7096a736fe25a16746560ac113a942164f37e9ce, Python 3.12.16: three [targeted regression tests](../tests/test_profile_verification.py) passed (success/failure/unrun classification, timeout, scope). All seven requested structural checks passed in one diagnostic invocation. This is a functional smoke run, not a timing benchmark; no CI speedup or safe check elimination is established. Full suite not run in this environment (onnx, onnxruntime, tokenizers absent).

## Proposed next experiment

Preregister a matched comparison before measuring: existing complete checks vs a diagnostic fast local loop followed by the same complete premerge gate. Use a fixed set of representative valid patches and deliberate bad patches across ledger, preregistration, generated site, links, authorization, runtime recovery and tests. Require the candidate to detect every mutation caught by the reference, with no stale or unverifiable successful receipts. Measure setup, queue, cold/warm process wall time, CPU, repeated edits, failed attempts, review minutes and time to independently accepted change. No inference about correctness beyond tested properties. Keep the simple complete baseline whenever a dependency, environment, verifier or policy is uncertain. Only after evidence warrants it, consider deduplicating artifact checks or introducing a revision-bound receipt; do not remove safety checks based on speed alone.
