# X662: Dory temporal evidence-packet discrimination

[Protocol](../../docs/timeqa-dory-evidence-selection.md) and
[hash-only manifest](manifest.json) frozen at 284f8863b8caee2b884f3fb1f0b41479cdd4d0f0.
The initial successful tokenizer check encountered a non-UTF8 log
parser error before inference; [correction](precheck-correction.md)
frozen at e17a101853cc87c2a6c2944cd5645564370e4b8f.
All ten prompts qualified (244–858 tokens); seven other fixed panel
rows stay on hold. Twenty real Dory Q4_K_M constrained forwards
completed with the logged one- and two-loop overrides.

| Arm | Both-order correct /5 | Correct views /10 | CPU s |
| --- | ---: | ---: | ---: |
| First option | 0 | not scored | not measured |
| Lexical overlap | 2 | not scored | not measured |
| Dory one loop | 1 | 4 | 348.750 |
| Dory two loops | 2 | 5 | 487.614 |

Second loop improves one pair at 39.8% more CPU (CPU per correct pair
348.750 to 243.807 s, -30.1%), but only ties the simple lexical
baseline; the frozen qualification gate failed. This is deliberately an
oracle-assisted exact support-packet discrimination test: the correct
packet is preincluded, and distractors are not certified semantically
wrong. It is not full-document retrieval, open-answer accuracy, or
held-out benchmark performance. No reserve labels accessed.

Inference wall 59.972 and 83.084 s; maximum child RSS 3,397,092 KiB
(cumulative). Verified download 132.551 wall s, runtime setup 70.594
wall s, dependency setup and CPU not measured separately. Precheck
2.212 CPU s (initial precheck separately retained), link 1.506 wall s.
No energy measurement. The [recount](audit.json) independently maps
raw constrained logits to frozen sentence indices and matches all
view/pair counts; runtime logs confirm loop metadata overrides.
Five new and sixteen earlier regressions passed. Keep lexical retrieval
as an inexpensive proposal; next test an independent frozen task with
a stronger exact temporal structure or explicit uncertainty and a
separate evidence verifier rather than tune these five.

## Reproduce

    python3 -m tools.x662_timeqa_dory prepare /tmp/x662/out /tmp/x656
    cmp /tmp/x662/out/manifest.json runs/X662-dev-001/manifest.json
    python3 -m tools.rehydrate_cpu_models --workspace /tmp/x662/model --backend dory --threads 6
    python3 -m tools.x662_timeqa_dory execute /tmp/x662/out /tmp/x662/model
    python3 -m tools.x662_timeqa_dory score /tmp/x662/out

Source reacquisition follows X656. No raw context or target text
published.
