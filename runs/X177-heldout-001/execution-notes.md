# Execution notes

Initial frozen implementation stopped in training before producing a model or any target scores: some single answer formula entries are numeric constants, not strings. A numeric constant is not an eligible exact binary reference formula. Explicitly classify non-string formula as unsupported in candidate and independent evaluator, preserving census. No change to registered eligibility or thresholds, no target outcomes observed. Re-freeze before retry.
