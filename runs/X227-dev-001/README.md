# X227: group commit and postcommit acknowledgement

**4/4 gates.** Same frozen X226 indexed source, reducer and case/nonce/outbox/cursor contract. Four group sizes (1,8,32,128), clean and matched 24 actual process exits per size (96 real exits); stage 3 forces a partial group commit if needed to preserve identical postcommit crash location. Acknowledgement ranges only observed after commit. Restart recovers any committed-but-unacknowledged suffix by reading durable cursor; no external message or actual action.

All 8 policies exactly match X225/X226's 10,433 canonical, 10,881 acceptance, 8,804 planned intents, 774 case state and 10,321 nonce rows. Exact crash positions, group rollback cursor and contiguous acknowledgement coverage, with six deliberately corrupted ack-range controls rejected. All six postcommit exits per size recovered committed acknowledgement ranges. Acknowledgement trace is an unbuffered local observer journal, not forced-disk external delivery; no process loss during trace append, only designated cuts.

| Group size | Clean wall (s) | Crash wall (s) | Crash ack ranges | Replayed inputs (24 exits) | Max retried per exit | Crash source bytes |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3.128 | 4.951 | 10,993 | 18 | 1 | 10,208,644 |
| 8 | 2.753 | 3.829 | 1,377 | 72 | 7 | 10,306,731 |
| 32 | 2.515 | 3.854 | 347 | 208 | 23 | 10,503,326 |
| 128 | 2.266 | 5.085 | 89 | 1,008 | 118 | 11,044,755 |

With no crash, K128 saves 27.6% wall vs K1, but with 24 exits it is 2.7% slower than K1. K8 saves 22.7% crash wall with only 72 retried inputs and maximum seven; K32 is almost tied in timing with more lost computation. This slice favors K8 under its frequent failure schedule, K128 when failures are absent; a measured workload failure rate and acknowledgement latency requirement should decide, not the largest batch. Maximum acknowledged range is K rows, not measured service latency. Parent/child memory, database footprint and trace read boundaries in audit. Ack-journal parse overhead is included in actual worker time and differs with range count. Single paired execution per policy, no statistically established optimum. Local synthetic input, planned intents only, no external effects, model or energy measurement.

[Protocol](../../docs/vendor-group-commit-ack-protocol.md) · [manifest](source-manifest.json) · [audit/timing](audit.json). Registered 91eb80416bd8ea843ed41442fc3c6b0fb9149268; frozen 3136182564a5a27be386247a3ca0c29c8d334b5c. Regenerate X224 prepare, X226 index and X216 reference.

```sh
m=runs/X227-dev-001/source-manifest.json
prep=/tmp/x224/prepare; ref=/tmp/x216/ref; idx=/tmp/x226/index
for k in 1 8 32 128; do python -m tools.x227_run "$prep" "$ref" "$idx" "$m" /tmp/x227/clean-$k clean "$k"; done
for k in 128 32 8 1; do python -m tools.x227_run "$prep" "$ref" "$idx" "$m" /tmp/x227/crash-$k crash "$k"; done
python -m tools.x227_audit /tmp/x226/index-clean /tmp/x226/index-crash /tmp/x227 /tmp/x227/audit.json
```
