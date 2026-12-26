# X220: mention is not assertion

**4/5 gates, overall failed.** Disjoint 112 source positions from the X216 tapes (16/email kind, excluding all X218 examples) ×12 deliberately controlled variants = 1,344 rows and 6,720 typed policy outcomes. All canonical observations accepted exactly; all 336 legitimate framed current assertions rejected, including explicit confirmation, current-status framing and affirmed quotation. All 896 nonassertions rejected by both model and scope rule. Accuracy on invalid cases is therefore not sufficient: the model was unable to accept any of the new legitimate variants.

| Policy | Canonical valid | Framed valid | Nonassertions accepted |
|---|---:|---:|---:|
| Strict | 112/112 | 0/336 | 0/896 |
| Normalized equality | 112/112 | 0/336 | 0/896 |
| Bidirectional NLI | 112/112 | 0/336 | 0/896 |
| Structural guard + NLI | 112/112 | 0/336 | 0/896 |
| Scope markers + guarded NLI | 112/112 | 0/336 | 0/896 |

**Exploratory diagnostic (not registered gate):** all 1,232 noncanonical text bodies entailed the candidate canonical proposition in the body→hypothesis direction at ≥0.90, including all 896 invalid nonassertions; zero reverse directions passed. Relaxing to one-way entailment would accept every framed assertion *and* every draft, quote, hypothesis, request, revoked statement, example, rehearsal and copy-edit prompt on these controlled cases. Bidirectionality is too restrictive, one-way entailment too permissive. Neither determines current assertion scope. No scope-marker quality gain here because the bidirectional model already abstained.

Actual CPU FP32 2,464 model pairs, 96,904 effective/96,992 padded tokens per repeat; wall30.406/27.953s, forward28.572/26.299s, peak604,320/593,344 KiB. 328,649,957 B model. Independently checked 1,344 receipts, exact repeated receipt bytes, six deliberate receipt corruptions rejected. No external authority or action test, no power claim. The quality gate failure is retained. Prefer authenticated, typed asserted event protocol for system-to-system facts; uncertain human prose stays proposal/clarification, rather than choosing a looser NLI threshold.

## Reproduce

[Protocol](../../docs/vendor-observation-scope-protocol.md) · [manifest](source-manifest.json) · [audit](audit.json) · [timing](timing.json). Registered 9f1080218753cdf7de28d9f064fbafb09ebf064c; frozen 842ea6f7dc26e180bcc1d9dc009ef4270073d039. X216 reference and X218 selection/model as pinned there.

```sh
man=runs/X220-dev-001/source-manifest.json
python -m tools.x220_prepare /tmp/x216/ref /tmp/x218/prepare/selection.json "$man" /tmp/x220/prepare
python -m tools.x218_run /tmp/x220/prepare/visible.json /path/to/fp32.onnx /path/to/tokenizer "$man" /tmp/x220/first
python -m tools.x218_run /tmp/x220/prepare/visible.json /path/to/fp32.onnx /path/to/tokenizer "$man" /tmp/x220/repeat
python -m tools.x220_audit /tmp/x220/prepare /tmp/x220/first /tmp/x220/repeat "$man" /tmp/x220/audit.json
```
