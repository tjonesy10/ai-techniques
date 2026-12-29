# X468: External FOLIO language-to-recurrent-rule shape transfer

**Reference update (2026-12-29):** [X474](../X474-reference-001/README.md) audited coverage by expert-corrected FOLIO/MALLS sources. Original scores below measure agreement with pinned anonymous shape labels, not semantic fidelity; coverage and corrected subset results are reported separately.

[Protocol](../../docs/wsp-folio-shapes-protocol.md) · [implementation](../../tools/x468_folio_shapes.py) · [independent audit](../../tools/audit_x468_folio_shapes.py) · [source adapter repair](adapter-repair.md)

**Three of six gates passed; no adoption.** Evaluated author-annotated FOLIO v0.0 premise sentences, not conclusion labels, with all model inputs from raw natural language alone. Original public legacy dataset at [pinned revision](https://github.com/Yale-LILY/FOLIO/tree/5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d), CC BY-SA 4.0; newer gated HF revision was unavailable. Four validation story groups and one train story had mismatched premise/formula counts and were excluded under the frozen rule. No source text, full annotations, or trained weights published. Initial key-schema abort fixed before measurements.

Train: 339 aligned stories, 1,668 premises, 1,008 supported, 74 abstract shapes. Validation: 69 aligned stories, 343 unique story premises (224 supported, 119 unsupported), 5 exact normalized text overlaps held by every arm. 214/224 supported gold shapes existed somewhere in train; ten did not, imposing a ceiling on flat shape classification. All 343 gold structural labels independently checked. These are canonical predicate/variable/constant equality-class shapes, not fully grounded semantic parses. X466 recurrence exercised on independently generated slot facts, not the original FOL entailment problem.

| Arm | Exact supported /224 | Supported top 5 /224 | Unsupported hold /119 | Wrong non-hold /343 | .90 gate correct / wrong |
|---|---:|---:|---:|---:|---:|
| Majority hold | 0 | 0 | 119 | 0 | 0 / 0 |
| Nearest TF-IDF | 106 | 106 (top1) | 59 | 127 | 40 / 17 |
| Word+char logistic | 131 | 183 | 105 | 46 | 54 / 7 |
| 48-unit recurrent | 79 | 132 | 81 | 120 | 43 / 14 |

Logistic was the strongest candidate (58.5% exact supported; 81.7% top5). The recurrent model reached only 35.3%/58.9%, despite 98.3% training-only smoke accuracy. Both learned arms and nearest failed all 11 actual multivariable cases; for 47 binary cases with fewer than two variables logistic/nearest got 7, recurrent 2. Among the 166 unary cases: logistic 124, nearest 99, recurrent 77. The .90 score gate is not calibrated: still 14 wrong recurrent proposals and seven logistic. Exact shapes are neither semantic grounding nor an execution authority. No user-facing actions.

Recurrent weights 407,724 bytes versus logistic coefficients 12,330,600 bytes (96.7% smaller, vocabulary/scoring code excluded), and prediction .00622 CPU s versus .04674 s (7.52x faster; token encoding included, batch boundaries differ). Nearest used same word+char representation with 2,933,740 bytes sparse training matrix, .03342 s nearest search excluding shared test vectorization, so not a complete standalone timing. Training CPU 5.922 s recurrent, 12.152 s vectorizer+logistic; whole primary 18.299 s, 615,956 KiB RSS. No energy inferred. Independent parser and indexed joins matched 224 gold and 609 non-HOLD candidate traces; 2/2 corruptions rejected, repeat byte-identical. Audit .127 CPU s.

**Next:** replace the flat 74-shape classification bottleneck with compositional predictions (typed operators, arity, ordered binding slots, co-reference) and structural validity checks, or evaluate a real pretrained model on disjoint text. Training exact and latency alone do not justify recurrent depth or direct neural authority. Do not tune on this validation cohort and then call it independent evidence.

Reproduce:
```sh
git clone https://github.com/Yale-LILY/FOLIO /tmp/folio
git -C /tmp/folio checkout 5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 tools/x468_folio_shapes.py /tmp/folio/data/v0.0 /tmp/x468
python3 tools/audit_x468_folio_shapes.py /tmp/folio/data/v0.0 /tmp/x468
python3 tools/x468_folio_shapes.py /tmp/folio/data/v0.0 /tmp/x468-repeat
cmp /tmp/x468/receipts.json.gz /tmp/x468-repeat/receipts.json.gz
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```
