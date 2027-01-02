# X663: actual Inkling cross-backend revision selection

[Protocol](../../docs/inkling-revision-cross-backend.md) frozen at
c2f7a873023ddc650ba11386f5df4f5f93d6b308; independent audit and
five synthetic score regressions frozen at
c6070979e037f6ea334611ffdabcaae8d6a00b69.

The attached workspace's 19 GiB available disk (rather than the
4.7 GiB available /tmp filesystem) permitted the pinned 7.76 GB
Inkling IQ1_S model to be restored and independently SHA-256 verified.
The pinned CPU runtime built successfully. All 24 real one-token
constrained predictions completed on the exact X655 prompts;
all precheck views at 106–124 tokens. Default Inkling checkpoint
settings; no loop override. CPU threads six, context 1024.

| Arm | Both-order exact /12 | Correct views /24 | Wrong non-HOLD views | CPU s |
| --- | ---: | ---: | ---: | ---: |
| X655 lexical | 8 | not scored | not scored | not measured |
| X655 Dory one loop | 2 | 9 | 9 | 232.695 |
| X655 Dory two loops | 6 | 16 | 6 | 324.284 |
| Inkling default | 3 | 11 | 10 | 839.734 |

Four Inkling wrong revision predictions would also produce the same
numeric answer as the correct scope. This is not an authorization test;
nothing was published or executed as a result of a model choice.
The frozen 9/12 both-order and zero wrong non-HOLD requirement failed.
CPU per correct task: Inkling 279.911 s, Dory two-loop 54.047 s
(historical, descriptive only). Not a causal comparison of architectures
or precision, or a new held-out benchmark. No tuning or inference retries.
The independent [recount](audit.json) matches raw logits and immutable
X655 options and labels.

Restoration: download/check 228.692 wall s, build 89.450 wall s;
dependency install and setup CPU unmeasured. Link 1.355 wall s,
inference process 145.439 wall s, peak child RSS 7,942,408 KiB.
No energy measurement. Five score/audit regressions pass.
Use the typed source-bound lookup instead of either model for known
revision syntax. Next use a fresh frozen real text task for the next
model experiment, rather than repeatedly tune the X655 panel.

## Reproduce

    python -m tools.rehydrate_cpu_models --workspace /path/to/writable/disk/models --backend inkling
    python -m tools.x663_inkling_revision execute /tmp/x663 /path/to/writable/disk/models
    python -m tools.x663_inkling_revision score /tmp/x663
    python -m tools.audit_x663 /tmp/x663
    python -m unittest discover -s tests -p 'test_x663_inkling_revision.py'

Allow at least 9 GB of actual model storage plus sufficient RAM.
Workspace sizes and availability are session-specific; this is not
a promise to retain the models between wakes.
