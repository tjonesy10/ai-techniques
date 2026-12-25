# X89 development run: multi-team credit and information boundaries

**Decision:** group-local credit is useful when actions genuinely factor by group; when needs cross group boundaries, local credit alone is insufficient. Provide the smallest task-relevant cross-team observation, and verify globally. This is a tiny single-step contextual bandit, not a full multi-agent RL system.

Preregistered [protocol](../../docs/multi-team-bandit-proving-ground.md) and [registration record](preregistration.json), commit `9b21c5491868c34d13c1a24f24a7b4c81d469c61`. Frozen candidate/audit commit `9796d74246e679d6eae2fd29ea26f75a06ca57ad`.

| Task / episodes | Individual global | Group global | Group local | Broadcast global | Broadcast local | Central global |
|---|---:|---:|---:|---:|---:|---:|
| local / 128 | 21.88% | 66.41% | 85.16% | 47.66% | 64.84% | 31.25% |
| local / 512 | 23.44% | 96.88% | 100.00% | 75.78% | 96.88% | 53.13% |
| local / 2048 | 25.00% | 100.00% | 100.00% | 96.09% | 100.00% | 89.06% |
| local / 8192 | 25.00% | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% |
| cross / 128 | 21.88% | 28.91% | 26.56% | 52.34% | 66.41% | 33.59% |
| cross / 512 | 25.00% | 35.16% | 25.00% | 75.78% | 96.88% | 52.34% |
| cross / 2048 | 25.00% | 50.00% | 24.22% | 96.09% | 100.00% | 92.97% |
| cross / 8192 | 25.00% | 50.00% | 26.56% | 100.00% | 100.00% | 100.00% |

Each cell = whole-team success averaged over eight seeds and a complete 16-context census (not external holdout). At 512 group-local 100% local vs group-global 96.875%, central 53.125%; hypothesis met. On cross task at 2048, broadcast-local 100%, group-global 50%, group-local 24.22%; hypothesis met. At 8192 group-global attains its 50% cross ceiling whereas group-local remains 26.56%; individual ceiling is 25% both tasks. Broadcast and central both 100%. Group-wide rewards alone may coordinate partially through correlated guesses, but correct information removes the bottleneck.

Independent oracle enumerates 256 individual deterministic policies and 65,536 joint pairs of group policies per task. Local/cross oracle counts: individual 4/4 out of 16, group 16/8, broadcast and central 16/16 (constructive exact policy). All learned policies respect their information ceilings. Exact symbolic construction already solves these known toy tasks, so there is no reason to learn them in deployment.

## Cost and verification

| Arm | Value cells | Entity updates per episode | Logical inference payload bits/episode |
|---|---:|---:|---:|
| Individual | 16 | 4 | 0 |
| Group | 32 | 2 | 8 |
| Broadcast | 64 | 2 | 10 |
| Central | 256 | 1 | 8 |

Count/reward-sum pairs per value cell; logical table size not measured RAM. Broadcast includes two parity bits and costs more message payload than central in this tiny design. Training feedback observations counted separately, not actual network traffic. Group-local receives two privileged group-specific labels rather than the same global reward. Candidate wall 3.068s, audit 5.039s; cumulative child peak RSS 14,308 KiB, single CPU Python 3.12.16. No energy or production latency claim. Per-arm CPU seconds in [summary](summary.json).

Independent implementation used integer ratio ordering and independently constructed bit tuples and action packing, replaying all 786,432 episodes / 1,703,936 entity updates, exact checking 384 table/trace checkpoints and 6,144 evaluated outcomes. Same-context hashes match across arms at each seed/checkpoint; eight deliberate altered receipts rejected. Candidate refit byte-identical. Full raw checkpoints include reward counts and action outcomes, SHA-256 `83d7a59fbdb322bd920f01f96b9a7601b58ae051eb2a04e5c3cddbc8629c41c6`.

```sh
python tools/multi_team_bandit.py /tmp/x89-rows.json
python tools/multi_team_bandit_audit.py /tmp/x89-rows.json
cat runs/X89-dev-001/rows.b64.part* | base64 -d | gzip -d > /tmp/x89-saved.json
cmp /tmp/x89-rows.json /tmp/x89-saved.json
```

## Limits and next work

Tasks, local/group decomposition and parity message are supplied, not discovered. Group controller receives both local bits and centrally selects its two decisions; this is not independent execution by individual agents or neural QMIX. Fixed-context one-step learning, no sequential state, stochastic transitions, competition, delay, message loss, genuine distributed training or external data. Eight seeds share the same 16 possible contexts. More reward observations, communication and table updates differ despite matched episodes. Next test sequential group tasks with partial observability and optional stale/missing messages, fixed information oracle, explicit communication cost and independent acceptance. Do not assume every organization benefits from team-local rewards.
