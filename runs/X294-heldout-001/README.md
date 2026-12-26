# X294: aborted before held-out scoring

Frozen commit `5c5dbb2bfcd90b4f65912365b0f978b4b8ac2699`. [Protocol](../../docs/sgd-mutation-admission.md).

Frozen raw-dialogue-ID disjointness assertion failed after training and calibration, before test scoring. Across raw sources, 128 ID collisions (1,277 train/307 test IDs); canonical serialized full-dialogue hash comparison found zero identical among those colliding IDs. This is a split-local identifier collision, not evidence of shared source text. We retain the stricter frozen rule; no test proposals/scoring or passed gate. Re-register on untouched test shards with structural IDs disjoint from training and all previous test shards; do not change score features or threshold rules based on this run. Calibration thresholds and partial calibration receipts preserved only.

No paid compute, external effects or power.
