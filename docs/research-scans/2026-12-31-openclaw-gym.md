# OpenClaw Gym: episode-level learning and evaluation

User-supplied resource: [immutable source revision 0517ac0](https://github.com/vincentkoc/openclaw-gym/tree/0517ac0ef991407cdb0988db5ffdfac06cfd5329). Reviewed README, LICENSE, training/evaluation guides and trace/accounting/episode source. MIT applies to Gym, examples and synthetic data; benchmark tasks and dependencies have separate terms. No installation or third-party execution.

## What transfers to our project

- A policy consumes a tool-capable request, returns a response, and receives the next request or terminal grade. Harbor grades the workspace independently of the agent. The trace retains decisions, attempt identity, tool timings, usage and outcome. Successful and valid zero-reward runs terminate; interrupted/ungraded episodes truncate with unknown reward, not zero. This is useful for valid offline RL, not just imitation of successful traces.
- Trace export rejects assessment episodes and conflicting response/accounting receipts; exports may still include raw prompt/action/tool data and need authorization, sanitization and source-group isolation. An unanswered request has no transition row. Preserve the episode-level interruption and full reserved cost separately.
- Accounting refuses incompatible model/status/token usage, reserves upper bounds for unknown or invalid completions, and does not report aggregate token totals when any component is missing. Provider accounting is not independent physical compute measurement.
- Author's one paired ShellBench result: same local 30B model and task, both reward 1, removing redundant directory-listing tool reduced requests 14→7 and tokens 91,292→40,012. Exec remained available; no capability/security claim, no generalization from a single pair.
- Synthetic SQLite example trains on 20 episodes, exports 60 transitions. Reported fresh 50,000-message test restores identical 20 rows in order while query VM steps fall 157,139→361. Index build/maintenance cost excluded, no complete resource advantage claimed. Training docs report query-conditioned index policies outperform a shared policy on mailbox queries while sender reward remains unchanged.

## Proposed integration (not executed)

Use a tiny, locally generated, read-only report/lookup task family with revision changes and interrupted attempts, borrowing the transition contract rather than the complete native harness. Freeze training/evaluation task families independently, compare fixed heuristic, compact decision model and language-model policy at identical task/budget/tool schemas, and score final outputs with the existing independent verifier. Track full lifecycle cost, valid failures vs unknown grades, and explicit authorization. Only move to Harbor/OpenEnv after an isolated worker and dependency/license qualification; keep held-out traces out of training. X594's fresh source-isolated causal comparison remains next.

Source receipts (SHA256, 2026-12-31):

    cc7acc59232526f40ef2e0bfb04b8fb14be54c0a90484d82d2d2fe45063103fc  README.md
    021abf1cacb291c2b0be92ab078d6c336f859f1bec9a3a3afbc039362971e31e  LICENSE
    bc24dc6712b0be10143c7754ef15532c82d6df2795bbf09677b3e9937dd69ea9  docs/evaluation.md
    5ff1e585f1020501da52bc792d7dea432b02e0f449fd915d1da54a56079b6a12  docs/training.md
    70c2812fab9453aba1f78289b5b9bf71b3d1579791ba2196067e529e6f8d34d3  src/openclaw_gym/accounting.py
    d9dc22f8d7f7830f5bc7968779e31a53dcced55bd2514f324c4cc6b4450fa497  src/openclaw_gym/episode.py
    b092f5b1c4502ef581e01249d24fa3a9fc20222beb144cddbbe9343f5124947d  src/openclaw_gym/trace.py
