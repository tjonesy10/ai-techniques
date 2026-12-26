# X313: repair Glaive reference format, replay the exact same model output

[Protocol](../../docs/glaive-reference-repair-replay-protocol.md). X312 stays unchanged as a reference-parser failure. The separate safe literal-envelope repair recovered 11/12 previously unreadable call annotations; one remains malformed. The alternate narrow tokenize parser agrees on all 24 first-assistant rows. All 24 model readouts, candidate digests, prompt digests and timing receipts unchanged; all 12 no-call rows byte-equivalent as JSON objects. Three repair gates pass. The preregistration kind was corrected from retrospective to contemporaneous because the replay **was** frozen before scoring; the sample and evidence remain retrospective, the original protocol and timestamp unchanged. No new model inference. X312's original minimum of 16 callable cases remains unmet; do not promote this retrospective replay as a fresh success.

| Recovered callable metrics | Result |
|---|---:|
| Correct tool (schema-valid model) | 11/11 |
| Exact generated call | 10/11 |
| Baseline top1/top8 | 6/6 |
| Combined top1/top8 | 10/11 |
| New/lost top8 | 5/0 |
| Prior measured case CPU / correct top8 | 58.477 seconds |

**Abstention remains a material limitation:** on 12 no-call first-assistant annotations, the model explicitly held on none, generated schema-valid calls on 11 and invalid output on one; baseline offered candidates on 8. No-call is a synthetic reference annotation, not a separate human assessment of what ought to happen. Nevertheless, proposing plausible arguments and having evidence or authority for the call are distinct tasks. Do not equate candidate recall with release correctness.

The replay used prior measured process 645.864 CPU s, 111.835 wall s, 3,284,860 KiB; no fresh model cost. 168 callable candidate checks re-audited, both reference envelope decoders agree and altered copied flag rejected. Literal decoder accepts only two distinct constant-string key/value pairs, bounded 4096 chars, then strict inner JSON and exact schema; no expression execution. No raw args or dialogue saved. Next frozen fresh Glaive cohort disjoint by tool names; explicitly measure call vs clarification/hold, plus literal source evidence gate, against unchanged prompt.

[Report](report.json) · [Audit](audit.json) · [Hashed receipts](rows.jsonl)
