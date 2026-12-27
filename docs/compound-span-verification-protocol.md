# X348: Does a general small model add value to a compact text evidence specialist?

X344 measured answerability, not semantic correctness of a proposed span. X345 showed that exact source membership is insufficient. X347 evaluates an actual pretrained 82 MB INT8 specialist. A small neural extractor + verifier is a plausible composition, but neither the cost nor safety improvement should be assumed.

## Source boundary

Same pinned original QuAC validation data and eligibility as X347 (first question only, unanimous author answerability, exact offsets, remove universal final CANNOTANSWER marker, no truncation, <=512 reader tokens). Exclude all X345 SQuAD article titles and all X347 QuAC page titles. Fixed new salt, six impossible and six answerable, distinct pages. Only seven eligible impossible source entries remain; this is a deliberately small fresh source-family pilot, not a representative benchmark. For each question select two disjoint 3-word source spans with no content-token overlap with question or any annotated valid answer; fixed salt; no source selection from model outputs. These are annotation-negative distractors, not independently human-verified semantic negatives. On positive questions the reference arm uses the original author span; on impossible questions the reference arm uses the second distractor. All candidate strings are exact in-source text. Source labels and reference condition are evaluation fixture construction, not given as metadata to either model.

## Frozen workflow

1. Actual X347 INT8 ONNX reader, one forward per question. Native top source span from <=30 token pairs and null-gap threshold from the **published X347 SQuAD-only calibration**; never refit on QuAC. Retain exact offset and lossless logits. No score against gold yet; freeze proposal receipts and all 48 prompt hashes in a second commit before any Dory or Inkling call.
2. Four prompts per question/backend: bare source answerability, verify actual neural proposal, verify wrong in-source candidate, verify reference/second distractor. Fixed A/B mapping set by salted key, no answer label in prompts. Restricted option and native greedy from same logits, with X344's capacity-preflight wrapper; 48 forwards each Dory one loop and Inkling three loops, six CPU threads, context 1,024. If overflow or runtime failure, abort honestly. No candidate edits, retries or model weight changes. Preserve option maxima, raw token, runtime and process receipts.
3. Compare release-all, reader native null threshold, reader calibrated threshold. For each LLM native and restricted readout: release proposal if bare says YES, if candidate verification says YES, or if calibrated reader **AND** candidate verification say YES. Last policy's simulated conditional cost charges only cases the threshold accepts; do not claim actual selective execution. Cost includes every attempted proposal and requested LLM case, no success means undefined cost per correct. Report setup/process CPU separately and model-specific per-case runtime (same hardware, sequential processes; no combined peak RAM claim). Cost-per-correct gate excludes setup but report both. Native invalid means HOLD. Exact match to any provided answer under fixed normalization is the sole correctness metric, and may undercount valid alternate wording. Factual support, semantic equivalence, and authorization remain distinct.

Six frozen restricted-verifier gates per model: at least one fewer wrong proposal release than bare, retain >=max(1,bare correct minus 1), accept <=2/12 deliberately wrong candidates, accept >=5/6 true references and <=1/6 second distractors, at least as many correct and no more wrong as the calibrated specialist alone, case-stage CPU per correct <=3x calibrated specialist. All six required for adoption; null denominator fails. Report each gate, plus native controls and known-label outcomes. No claim that 12 questions measure broad safety or model independence.

Audit verifies source hashes, all offsets, proposals recomputed from raw neural logits, prompt hashes, labels and policies independently from model TSV and manifest, and rejects a deliberate modified scored row. No raw source passage or answer text republished; native token byte receipts are restricted choices, no generated continuation. No power or deployment claim.

```bash
PYTHONPATH=. python -m tools.x348_compound_span_guard --source /tmp/x345-source --quac /tmp/x347-source/val_v0.2.json --model /path/to/tinyroberta-squad2 --output /tmp/x348 --prepare-only
# After source freeze: same arguments --propose, publish proposal and prompt manifest.
# After prompt freeze: --workspace /path/to/models --backend dory1, then inkling3.
# Same source arguments --score and --audit.
```
