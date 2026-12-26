# X273: native chat and bounded decoding

[Frozen protocol](../../docs/chat-template-small-models.md). Same pinned community Dory Q4_K_M one-loop and Inkling IQ1_S three-loop CPU configurations as X271/X272. Twelve new public OpenBookQA test questions, disjoint from X272; three arms per model, 72 actual prompt forwards and bounded greedy generation, all completed. No training, spending, GPU or power measurement.

## Results

| Backend | Arm | Raw first correct /12 | Forced first correct /12 | Full strict correct /12 | Full invalid | EOG /12 | Generated tokens | CPU s / full correct |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| dory1 | direct | 10 | 10 | 10 | 0 | 0 | 12 | 4.34 |
| dory1 | instruction | 7 | 7 | 0 | 12 | 0 | 96 | undefined |
| dory1 | chat | 7 | 7 | 7 | 0 | 12 | 24 | 10.11 |
| inkling3 | direct | 2 | 9 | 2 | 10 | 0 | 12 | 137.58 |
| inkling3 | instruction | 0 | 5 | 0 | 12 | 0 | 96 | undefined |
| inkling3 | chat | 0 | 2 | 0 | 12 | 0 | 96 | undefined |


Both preregistered adoption gates fail. Dory chat did follow the requested answer format and emitted EOG on all 12 cases, whereas the explicit instruction without chat continued writing after the first letter in all 12. However, the cheap direct one-token baseline scored 10/12 vs native chat 7/12 (three regressions, no gains), at 4.34 vs 10.11 case CPU seconds/correct. Inkling's direct raw first token scored only 2/12, but forcing a one-token choice from the same logits scored 9/12 (30.57 CPU seconds/correct). Native chat scored zero under the eight-token protocol: every one of the 12 samples opened a model thinking segment despite the template's explicit effort level 0; none reached EOG or a parseable final answer. The exact chat prefix is therefore not sufficient to disable thinking on this quantized model/runtime. This is a budget and interface failure, not evidence that the model cannot solve the questions if allowed to finish. Its forced first-token chat choice is scored diagnostically (2/12), but choosing a letter at the role-token step is not equivalent to extracting a final answer.

## Resource boundary

| Backend | Whole process CPU s | Wall s | Peak RSS KiB |
|---|---:|---:|---:|
| dory1 | 236.49 | 43.01 | 3,277,792 |
| inkling3 | 1304.83 | 274.03 | 7,164,032 |


Case metrics cover context creation and generation; first-token and full-generation costs are separate. Process receipts include shared load and cleanup. Hashing before inference can warm filesystem cache; source preparation, compiler time, weight hashing and audit are outside model process measurements. Zero-correct arm cost per correct undefined, not zero. No energy inference.

## Verification and next action

Independent main-file audit verified 12 disjoint IDs, 72 rendered prompt hashes, 72 first-token raw and constrained choices and 72 full responses, timing/caps, and eight parser controls. No missing records. All four non-direct model/arm combinations completed; both chat adoption gates failed. This audit is not a separate model replication. This is the first tested literal single-user expansion of the **embedded quantized checkpoint templates**, not a verification of vendor production formatting. Do not reinterpret eight-token truncation as broad quality.

Next freeze three Inkling policies on new question IDs: direct restricted label, explicitly prefilled final-response channel (document this as a forced-output intervention, not default chat), and native thinking with a larger capped output budget. Distinguish no final response from incorrect response, independently verify final-answer extraction, compare CPU per accepted answer and count reasoning tokens. Do not tune on X272/X273 IDs.
