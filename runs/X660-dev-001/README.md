# X660: frozen TimeQA target alignment — HOLD

[Protocol](../../docs/timeqa-target-alignment.md) frozen in
39a6b9426129bbe6cba95f5050ebae1ca6d29108. Both source file identities
and selected input bindings were checked by the frozen program before
comparison. The first execution failed at the strict target-shape gate;
two further executions reproduced the same failure with no output.
All four new and four previous synthetic regressions passed, but the
actual panel does not satisfy the registered target contract. No
alignment counts, offset accuracy or model scores can be claimed.
The initial wrapper failed to capture the exception detail; the
subsequent direct command exposed the error and the two timed replay
attempts preserved the exact failure class. See [timing](timing.json).
Do not change the frozen comparator or reinterpret decisions. Next
register a separate target-shape census (including missing, empty list,
empty string, wrong type), then compare compatible rows with explicit
holds for incompatible rows, retaining all twelve inputs. Reserve
targets remain unexamined.

    python3 -m tools.x660_timeqa_alignment /tmp/x656
    python3 -m unittest tests.test_x660_timeqa_alignment tests.test_x659_timeqa_blind -v
