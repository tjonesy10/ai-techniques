# X50: actual tiny-model interpretation on SVAMP

Registered at 433393e34be0ba2e50c1efffb334ec15924a80ed. 24 fixed externally authored one-operation word problems (label-balanced selected public slice, not secret or source's full 1000-case open-expression benchmark), two orders and two context arms each. Qwen 0.5B instruct and MDLM 169.6M base masked-selector, 192 real CPU calls. All six offered expressions are syntactically valid, exact execution does not certify the semantic choice. Author equation answer used only in independent scorer, not model prompts.

| Policy | Full question correct / 48 | Body-only correct / 48 | Full call seconds | Body call seconds | Full both-orders correct / 24 |
|---|---:|---:|---:|---:|---:|
| Qwen | 11 | 10 | 28.017 | 28.418 | 0 |
| MDLM | 8 | 8 | 6.016 | 5.469 | 0 |
| First option | 8 | 8 | not measured | not measured | 0 |
| Fixed lexical heuristic | 20 | 8 | not measured | not measured | 10 |

Qwen 3 paired gains, 2 losses, 43 ties from including question, no task solves both option orders, flips selected formula on 23/24 full tasks; 65/96 responses choose letter B. MDLM 95/96 responses choose A, full vs body 48 ties, flips formula 24/24. Full input Qwen 7246 tokens, MDLM 5276 (different tokenizers, not equal compute); per correct full question times 2.55s / .752s respectively. Setup 1.020s / 1.866s, actual end-to-end 59.36s / 18.62s. MDLM much faster here but accuracy at constant-first baseline, not a useful improvement. Full lexical heuristic 20/48 beats both neural selectors on this slice, but still wrong on 28/48; its runtime was not measured. Neither model meets registered criterion. No model-based autonomous translation route supported. A strong next test should be a better representation / data-trained specialist or genuinely stronger independently pinned model against these baselines on fresh tasks, with calibrated review and uncertainty; do not merely add an exact calculator after a weak selector.

Verified all 192 receipts, source arithmetic and label/prompt hashes reconstructed independently; six corrupted controls rejected; no Qwen cached/truncated calls, no MDLM truncation. MDLM logits recorded, not independently re-executed. Claim limited to these checkpoint/prompt adapters: different training, architecture, size and tokenizers, no controlled AR vs non-AR comparison. Two option orders correlated, source publicly accessible, training contamination unknown. No watts or USD. Baseline question absent intentionally forces an ill-posed guess; not a deployable policy. See [protocol](../../docs/svamp-selection-proving-ground.md).
