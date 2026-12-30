# X545: retrospective source-coordinate receipt integration

[X544](../runs/X544-dev-001/README.md) froze a different TAT-QA cohort but
the dev and train sources lack published coordinate labels. Preserve that
blocked experiment. Use the existing X543 test_gold source in a separate
retrospective integration experiment, not a new holdout and not a correction
of X543. SHA256
c4d08418359c1d76468dec420ee748a37f48c06b63cb8ec2766f19d5d314b597.

Reuse the exact conservative qualification, selection, and replay functions
frozen in [X544](qualified-source-observations.md), with the same six gates
except the source-count gate is 277 documents and 1,663 questions. The
same test_gold was scored in X543; this tests new behavior of the durable
receipt runtime, not new data generalization. No training, learned proposer,
answer computation, new semantic proof, authorization, or resource adoption
claim. Freeze before executing replay; if aborted, preserve the failure.
