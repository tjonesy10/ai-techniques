# X655: actual looped Dory source-revision intent

[Protocol](../../docs/spdx-text-revision-proposals.md) and exact
[prompts](inputs.tsv), [manifest](manifest.json) and [authored contracts](contracts.json)
were published before inference in eed51c0ca20bc24c0eff6eec678406d4b504e363.
Twelve authored development requests use distinct IDs with identical
metadata in three pinned public SPDX snapshots; these are not independently
authored human benchmarks. Each request has two option orders.

| Arm | Both orders correct /12 | Correct views /24 | Wrong non-HOLD views | Equal-value wrong scope | CPU s |
| --- | ---: | ---: | ---: | ---: | ---: |
| First option | 0 | — | — | — | not timed |
| Conservative text parser | 8 | 16 | 0 | 0 | not timed |
| Dory one loop | 2 | 9 | 9 | 3 | 232.695 |
| Dory two loops | 6 | 16 | 6 | 2 | 324.284 |
| Typed scope oracle | 12 | 24 | 0 | 0 | not timed |

Actual Dory one and two loop overrides were observed; all 48 forwards
completed. More recurrent compute improved order-stable accuracy here
(+4/12), but did not beat the simple parser or meet 10/12 minimum.
CPU rose 39.4% overall; CPU per both-order correct fell from 116.35 s to
54.05 s (53.5% reduction). This is not an adoption result. Both depths
still chose a wrong valid version whose metadata was identical to the
intended source. Strict independently supplied scope held those
proposals, along with unsupported-version and ambiguous-intent errors.
There were 7 and 12 exact view-level accepted projections, respectively,
and zero wrong guarded releases under the typed-oracle fixture.
No real authority, durable settlement or autonomous intent recognition
is established by this guard.

Setup: 163.875 wall s and 387.577 CPU s, including pinned model
download/build/dependency installation, plus 1.714 s wall probe linking
(CPU unavailable separately). Inference process wall: 40.659 and 55.971 s;
child RSS high-water 3,275,336 KiB reported cumulatively. No timing of
the simple parser, network source reacquisition or full worker lifecycle;
no energy measurement.

[Score](score.json), [audit](audit.json) and
[setup](setup.json) record actual results. The separate audit reads all
48 raw logits and re-evaluates 36 source rows without the candidate
lookup implementation, matching every decoded scope and correctness
outcome. This is not independent human intent labeling or a second
inference run. Preregistered adoption gate failed; use direct
explicitly scoped reads, and require clarification or confirmed
intent for ambiguity. Next test a fresh, independently authored
revision-sensitive language task instead of tuning these 12.

## Reproduce

    python3 -m tools.x653_durable_source_anchor --fetch /tmp/x655/assets
    python3 -m tools.x655_revision_proposals prepare /tmp/x655/assets /tmp/x655/out
    cmp /tmp/x655/out/inputs.tsv runs/X655-dev-001/inputs.tsv
    python3 -m tools.rehydrate_cpu_models --workspace /tmp/x655/model --backend dory --threads 6
    python3 -m tools.x655_revision_proposals execute /tmp/x655/out /tmp/x655/model
    python3 -m tools.x655_revision_proposals score /tmp/x655/assets /tmp/x655/out
    python3 -m tools.audit_x655 /tmp/x655/out /tmp/x655/assets

Receipt-only exact recount uses the published raw files instead of new
inference. All source bytes are reacquired, not republished.
