# Agent-assisted maintenance: turn recurring failures into evaluations

Reviewed [Theo's December 24 thread](https://threadreaderapp.com/thread/2136193752117252340.html) from the maintainer, including its first-hand but unquantified account of using coding agents for maintenance. The temporary subscription promotion is dated and is not assumed available. The thread is inspiration, not authorization to inspect personal logs, change account retention, close issues, spend money or operate other machines.

The valuable idea is learning from real failure history instead of accumulating generic instructions. Pair with our [adversarial code audit](adversarial-code-audit.md) and [instruction evaluation](agent-instruction-quality.md). Our proposed loop:

1. **Observe:** collect repository-owned, non-sensitive task receipts, CI durations, failure traces, peak working memory and tool wait time. Group by root cause, not number of log lines; preserve raw evidence only where authorized and needed.
2. **Reproduce:** convert a recurring failure into a minimal deterministic fixture that fails on the old revision. Keep valid counterpart cases. Separate model/prompt failure, tool/runtime failure, environmental failure, and incorrect evaluation.
3. **Challenge:** independent reviewer seeks a hidden precondition, unobserved caller or counterexample before approving a proposed repair. Never manufacture a claimed speedup to motivate search.
4. **Improve:** change the smallest applicable mechanism. Compare baseline and candidate with identical workload and resource budgets, including adverse conditions. Record null and negative results. For tests, measure fault-detection coverage as well as elapsed time; for cleanup, investigate dynamic callers and supported compatibility before removal.
5. **Compound:** keep reusable tests and versioned candidate changes. Rank improvements by validated avoided cost and risk. No automatic changes to authority, data retention, billing, migrations, destructive operations or external services.

## Concrete first application

Use the repository's existing public experiment reports and synthetic fault fixtures, not private agent chats. X415 already demonstrates ambiguous external-effect recovery; its next fixture should check fresh read authority after a positive receipt, before and after a restart/revocation, against an independent provider state. Retain X413–X415 negative controls. For operational improvements inspect the existing checks workflow: dependency installation, three ledger validators, generated-scoreboard/site freshness, links and unit tests. Capture actual phase times before optimizing; test a deliberately invalid ledger, stale generated page and meaningful runtime regression to ensure any CI consolidation has not removed detection. No faster CI or test deletion has been established.

Treat this as a Q07/Q10/Q12/Q13/Q14 research method. Track corrected recurring failures, accepted results per CPU-second, median/p95 wall waiting and peak memory, CI fault recall and false positives, human review cost, and setup/maintenance. Stop a bounded hunt once repeated independent searches uncover no verified material change. Leave the wider continuing research in place. No experiment or external workflow was executed for this review.
