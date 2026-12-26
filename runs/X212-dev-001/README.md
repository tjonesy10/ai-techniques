# X212: proactive follow-ups using source-derived business state

**3/3 preregistered gates.** On three public 14-day Vendor Onboarding tapes, the policy predicted all **16/16** hidden follow-up events at the exact case and date and no extra events across 2,127 case-cutoffs. A calendar-only timer proposed 24, including all 16 true and 8 unnecessary reminders. A pause/closure guard alone did not improve it. Checking whether the supplier actually owes anything eliminated every false positive in this small fixture.

| Candidate | True positive | False positive | False negative | Precision | Recall |
|---|---:|---:|---:|---:|---:|
| Three-day silence | 16 | 8 | 0 | 66.67% | 100% |
| + pause/closure guard | 16 | 8 | 0 | 66.67% | 100% |
| + received/required/invalidated revision state | 16 | 0 | 0 | 100% | 100% |

Input isolation: 1,568 email/user typed observations, 42 report cutoffs. The worker received separately generated visible JSON containing neither hidden follow-up events, original sequence numbers nor causal-parent IDs. Only the separate verifier reads target markers; it independently reconstructed every cutoff prefix and expected decision, checked all 2,127 receipts / 6,381 policy outcomes and six corrupted receipts. Repeat byte-exact. No duplicate within a silence stretch. The 479 case-cutoffs with no observed family subject are not silently assigned a family; 7/16 due predictions are in that unknown-family stratum, where every family starts with missing requirements and no subject evidence has yet arrived. No specific action subject is inferred. The remaining 9 due cases had known family. Action fields, attachments, actual external sending and complete daily reports are untested.

Worker wall 0.0222/0.0226s; preparation 0.0118s, independent audit 0.0533s; peak worker RSS 14,388 KiB. Joint policy costs, not per-policy throughput. No model, API call, money or power measured. Tiny positive count, already public authored fixture; 16/16 is not a proof of broad autonomy. The natural-language mailbox rendering and parsing are excluded.

## Reproduce

[Pinned policy and sources](source-manifest.json), [protocol](../../docs/vendor-proactive-followup-protocol.md), [audit](audit.json), [timing](timing.json). Registered 7fe00d9ec47b27c455f18e4407529e4d83f31db9; implementation d970e1002191a4c913b73861d9d884b928808b46. Acquire pinned public data and policy file; do not execute upstream scripts.

```sh
python -m tools.x212_prepare /path/to/vo-tapes /path/to/vendor-policy.md /tmp/x212/prepare
python -m tools.x212_run /tmp/x212/prepare/visible.json /tmp/x212/first
python -m tools.x212_run /tmp/x212/prepare/visible.json /tmp/x212/repeat
python -m tools.x212_audit /path/to/vo-tapes /tmp/x212/prepare/visible.json /tmp/x212/first /tmp/x212/repeat /tmp/x212/audit.json
```

**Next:** verify proactive policy against observation and cache corruption, with delayed action revalidation, then build a source-bound business state model for more than follow-up timing. Fresh independently generated schedules needed before broader claims.
