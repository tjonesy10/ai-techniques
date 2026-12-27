# X336: Does Inkling's fact decomposition transfer to natural text?

Use [Google BoolQ](https://huggingface.co/datasets/google/boolq), CC BY-SA 3.0 per dataset card, official 9,427 train/3,270 validation, downloaded converted Parquet, SHA-256 pinned in runner. Not a new official BoolQ accuracy score: construct eight balanced pairs from 16 distinct official validation rows with unmodified natural-language passage and question (one added question mark). Select by salted row-index hash and fixed 150–580 passage byte and 10–100 question byte bounds, no duplicate passage or question, eight yes/eight no; two pairs for each joint answer. No reading or scoring model outputs before manifest/protocol publication. Public task labels select balance only; prompts do not include labels. Do not archive source texts; preserve row indices and hashes for reproducibility.

24 actual one-token forwards each Dory1 and Inkling3 using 1024-capacity probe: direct joint four-way answer from both passages versus two independent evidence-reading prompts, then deterministic pair composition. Each fact read is YES, NO, UNKNOWN, CONTRADICTORY; latter two lead to abstention. Options rotate via hashes. Actual direct and composed time/token sums plus startup/preflight CPU, wall, RSS; native and restricted from same logits. Record exact individual facts, both-facts correct, direct errors despite both facts correct, composed pair correctness, false BOTH-YES, unresolved. Since true pair is known, wrong conjunction isn't permission to act. No real tools, training neural models or paid compute.

Cheap strong reference: official train-only logistic regression with question unigram/bigram and passage unigram TF-IDF, 12k max per view, C=1, liblinear, fixed random state; exact selected question or passage duplicates excluded. Both labelled facts predicted separately and composed. Charge complete training and inference CPU and coefficient size. Constant YES_YES is 2/8 by design. No classifier fitting before model experiment freeze.

Per backend five restricted gates: >=14/16 facts, >=2 more correct pairs vs direct, zero false BOTH-YES, composed case CPU <=2x direct, more correct than trained lexical pair baseline. Independent natural passages mean this is composition/read reliability, not multi-hop reasoning. Small short-passage stratified dev set; pretraining contamination unknown. Audit reconstructs all 48 readouts/96 choices and recomputes lexical predictions; altered copy rejected. No power measurements.

```bash
# Python env with pyarrow, scipy, sklearn (versions recorded)
python -m tools.x336_boolq_compose --source /tmp/boolq --workspace /path/to/models --output /tmp/x336 --backend dory1
python -m tools.x336_boolq_compose --source /tmp/boolq --workspace /path/to/models --output /tmp/x336 --backend inkling3
python -m tools.x336_boolq_compose --source /tmp/boolq --output /tmp/x336 --score
python -m tools.x336_boolq_compose --source /tmp/boolq --output /tmp/x336 --audit
```
