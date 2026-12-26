# X169: compact FinQA operator-intent proposals

**Result: primary gate failed narrowly on unsupported-class rejection.** The compact word model reached 91.47% accepted precision and accepted 54.35% of supported requests, but rejected 89.58% of unsupported requests (required 90%). Neither learned arm should authorize an answer.

## Design and measurements

[Preregistered protocol](../../docs/finqa-intent-proposal-protocol.md), [source manifest](source-manifest.json), [registration](preregistration.json). Registration commit `9a2c1b974353e66214874b6fc141f90b2ece78f9`, frozen implementation `4d2b51b0c9d8ff969dd4cd9955a771b434cdb54d`. [FinQA primary paper](https://aclanthology.org/2021.emnlp-main.300/) and original MIT-declared repository at pinned commit. 6,251 train, 883 development and 1,147 test questions from disjoint earnings-report groups (2,110/299/380). Inputs are only the question, never source values, answers or gold programs. Eight most frequent training operator sequences define supported labels; 955 supported and 192 OTHER test questions. This is exact agreement with annotated operator sequences, not verified financial calculations, source binding or unique semantic intent.

| Policy | Correct / accepted | Accepted precision | Supported coverage | OTHER rejection | Supported top-3 | Test scoring time |
|---|---:|---:|---:|---:|---:|---:|
| Majority | 367/1147 | 32.00% | 100.00% | 0.00% | — | 0.00020 s |
| Fixed lexical | 350/607 | 57.66% | 53.19% | 48.44% | — | 0.01010 s |
| Word TF-IDF + LR (primary) | 493/539 | 91.47% | 54.35% | 89.58% | 90.58% | 0.02316 s |
| Word + character TF-IDF + LR (exploratory) | 549/602 | 91.20% | 60.63% | 88.02% | 92.98% | 0.11825 s |

Both learned arms selected 0.70 on development alone; word dev precision 91.48%, OTHER rejection 93.04%, rich 91.70% and 91.77%. Word incorrectly accepts 20 OTHER and 26 wrong supported sequences; rich accepts 23 OTHER and 30 wrong supported sequences. Correct supported coverage (not just accepted coverage) is 51.62% word, 57.49% rich. Nine test questions have literal strings seen in training/development; on remaining 1,138, word precision 91.39%, OTHER rejection 89.42%, rich 91.26%, 88.36%. Top-1 all-class accuracy is 75.59% word vs 77.24% rich, including OTHER. Top-3 candidate coverage does not establish correctness and is limited to supported labels.

Word fit 0.574 s and serialized model 1,041,409 bytes; rich fit 2.619 s, 2,743,346 bytes. Repeat test scoring 0.02447/0.13352 s respectively. Pickle size is not resident memory. Whole process peak RSS 436,292 KiB / 428,156 KiB repeat includes loading data and both models. No energy measurements. The richer model provides additional true candidate coverage at higher cost and more wrong releases; it did not meet the OTHER gate.

The independent audit checks all 8,120 dev/test policy receipts (4 × 2,030), independently parses all 8,281 source programs, compares byte-exact repeated predictions, and rejects six intentional corruptions. See [audit](audit.json) and [timing](timing.json), [repeat timing](repeat-timing.json); compressed receipt files contain IDs and derived labels/probabilities, not source questions or answers. No released model or source data. Candidate generation is valuable, but identification of unsupported semantics, operand binding, evidence and authority remain separate gates.

## Reproduction

Obtain exact source files from the pinned author repository and verify the manifest. Python 3, scikit-learn 1.8, NumPy 2.3.5, local CPU. Run:
```sh
python tools/x169_run.py /path/to/finqa
python tools/x169_run.py /path/to/finqa --repeat
python tools/x169_audit.py /path/to/finqa
```
