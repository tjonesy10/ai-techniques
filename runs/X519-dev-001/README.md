# X519 — independent recurrent specialist handoff

**Result: 2/5 gates; do not adopt the learned relay.** It repairs the incompatible linear charts, but loses almost half of nonlinear-chart composed executions despite 98.44% standalone accuracy.

| Chart | Handoff | Every transition correct | Final correct | All four two-step swaps correct |
|---|---|---:|---:|---:|
| Linear | Raw | 14/1536 | 28/1536 | 0/192 |
| Linear | Aligned | 1536/1536 | 1536/1536 | 192/192 |
| Linear | Typed | 1536/1536 | 1536/1536 | 192/192 |
| Linear | Exact | 1536/1536 | 1536/1536 | 192/192 |
| Nonlinear | Raw | 15/1536 | 33/1536 | 0/192 |
| Nonlinear | Aligned | 712/1536 | 857/1536 | 96/192 |
| Nonlinear | Typed | 1441/1536 | 1441/1536 | 177/192 |
| Nonlinear | Exact | 1536/1536 | 1536/1536 | 192/192 |

Standalone specialists: 768/768 linear, 756/768 nonlinear. Individual correct stage counts for aligned nonlinear 4819/7680, typed 7255/7680; whole-trace exactness is the stricter primary interpretation of every-stage success. Reset every-stage counts 6/18, mismatched 13/13, for linear/nonlinear respectively. All six arms and both repetitions: 36,864 trajectories, 184,320 independently replayed stage transitions, 105,024 correct-stage one-bit mutants rejected. 2,038 one-bit changes to *already incorrect* proposals repair them instead of corrupting them; these are not invalid-candidate controls. Trace digests and all non-time counts exact across replays.

The linear learned relay cost per all-stage-correct trace is 1.12x/1.20x typed and 5.76x/5.87x exact; nonlinear 2.38x/2.25x typed and 11.42x/12.02x exact. Timed CPU includes transition/relay fitting (allocated to every applicable arm), decode and exact verification; synthetic fixture/codebook creation and the independent mutation audit are excluded, so real deployment costs are not measured. Relay payload 48 bytes FP64 vs one byte typed state, excluding transport framing. Full chart+weight storage 13,632 bytes/seed typed; 16,320 with relay. Exact integer execution has no learned array storage. No energy or hardware claims.

Frozen gates: 1 exact replay and corruptions PASS; 2 standalone qualification PASS; 3 relay quality improvement FAIL (linear only passes); 4 proximity to typed and negative controls FAIL (linear only passes); 5 economic adoption FAIL. Do not tune on these seeds. The mismatched control preserves individual transition fits but breaks the inter-specialist chart; the no-message control loses input. A recovered final state is not proof of correct intermediate reasoning (145 nonlinear aligned traces had right finals but wrong earlier states).

## Reproduction and decision

Protocol: [X519 preregistration](../../docs/learned-specialist-interface-protocol.md), frozen commit c4192a1f46406dbeba161d551b5df6a0e6854f38. Run `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.x519_specialist_relay runs/X519-dev-001/result.json` with requirements.txt. Regression: `python -m unittest tests.test_x519_specialist_relay -v`. Tool and data are synthetic; this is not replication of Watermelon, where latent representations are learned by actual language models. Here fixed charts encode known state and fitting is affine. The result isolates a concrete typed-state boundary for heterogeneous integration: do not use a latent-only channel as authority; preserve independently checkable current state and require joint swap/long-depth qualification. An exact operation wins outright for known rules. Next integrate typed decision proposals into a persistent worker with revisioned evidence and exact recovery, and qualify any learned operator against an independently specified nontrivial task rather than further polishing this toy relay.

Verification: 4,469 ledger records, 61 pinned resources, all Markdown links and preregistrations valid; full suite 558 tests (557 passed, one skipped).
