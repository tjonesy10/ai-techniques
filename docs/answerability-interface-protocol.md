# X344: Does the answerability readout interface change small-model decisions?

X340 used a four-option answer interface on answerable BoolQ and neither model found an eligible release threshold. [X342](choice-stability-protocol.md) tests added abstention on answerable OpenBookQA. Here the ground truth includes genuinely **source-annotated unanswerable** questions, while the epistemic decision "I cannot tell whether it is answerable" remains a different HOLD.

Use [Stanford SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/), official dev-v2.0 JSON, publisher CC BY-SA 4.0; exact SHA-256 pinned equals original file checksum in [Hub metadata](https://huggingface.co/datasets/rajpurkar/squad_v2/blob/fa4841721584174c3d4bdbc9c6366a32dc7f4bdf/dataset_infos.json). New source for lab. Eligible paragraphs 150–650 UTF-8 bytes, at least one question per answerability label 10–110 bytes. Answerable annotations must all exactly match original offsets; unanswerable must have empty answers and is_impossible. Sort article titles by SHA of salt+title; select one salted paragraph from each first eight titles, one salted question per class in each. Matched contexts, 8 answerable and 8 unanswerable questions. Fit separate lexical baseline on 80 similarly matched paragraphs from remaining article titles (160 questions), no article overlap. No source question, answer or passage text republished. Source labels used to construct balanced panels and verify answer spans, never answer text/label included in prompts. Public development split, possible model pretraining exposure, source annotation is not independently adjudicated.

Three independently generated one-token prompts per case:
- Letter2: two choices YES/NO with salted semantic-to-letter mapping.
- Semantic: prompt explicitly requests YES/NO; pool one-token variants YES/Yes/yes and NO/No/no, with/without leading space, exact token piece match. Probe output A/B maps to YES/NO internally, not a forced letter token response.
- Letter4: same relative YES/NO order with UNKNOWN/CONTRADICTORY inserted by salted sort. These are model uncertainty about *whether evidence supports an answer*, not correct labels for impossible questions.

Identical passage/question and opening instruction in all three. Different output prompts, allowed-vocabulary and tokenization are an **interface package** effect, not a pure hidden-activation or single-token causal claim. Actual native greedy and restricted choices from same next-token logits; no native format recovery beyond trimmed exact letter or case-insensitive exact YES/NO. New C++ probe emits variable label count maxima and full-vocab logsumexp; preflight all 48 inputs/model, 1024 context, six CPU threads, fixed Dory1 and Inkling3 checkpoints. 96 forwards, 256 label logits; output score not answer span generation. A cheap content-word overlap baseline selects threshold using the 160 fit questions only, tie lower false YES then higher threshold. Also report constant-class baseline 8/16.

Six preregistered semantic gates per model vs letter2 restricted: >=2 more correct; no more false YES on impossible cases; >=6/8 correct in both classes; CPU <=1.15× letter2; correct at least cheap. Six extra-option gates: correct >=letter2−1; >=2 fewer false YES; >=6/8 answerable correct and >=5/8 impossible correct; CPU <=1.15× letter2; at least cheap. Hold/invalid never correct, report false YES/NO independently. Report all native/restricted, prompt tokens, per-case CPU, process CPU/wall/RSS; overlap fit+held CPU measured separately. No real-world authorization or power claims. Audit every readout and official label from pinned source; altered copied scored row rejected. Tiny panel, no tuning on held or post-hoc interface choice.

```bash
python -m tools.x344_answerability_interface --source /tmp/x344-source --output /tmp/x344 --prepare-only
python -m tools.x344_answerability_interface --source /tmp/x344-source --output /tmp/x344 --workspace /path/to/models --backend dory1
# repeat inkling3, then:
python -m tools.x344_answerability_interface --source /tmp/x344-source --output /tmp/x344 --score
python -m tools.x344_answerability_interface --source /tmp/x344-source --output /tmp/x344 --audit
```
