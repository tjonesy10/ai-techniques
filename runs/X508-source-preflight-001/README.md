# X508: MathQA source admission preflight

Source-only group admission and development annotation inspection, **not a held-out result**. Following [X507](../X507-heldout-001/README.md), test whether an outside explanation could identify an operator and operands independently of a small model's confidence. [MathQA paper](https://aclanthology.org/N19-1245/), [publisher dataset page](https://math-qa.github.io/), [HF card (Apache-2.0)](https://huggingface.co/datasets/allenai/math_qa/blob/c4f1cc784c04c4957b50c97858f23893b633eea6/README.md). Retrieved [publisher archive](https://math-qa.github.io/math-QA/data/MathQA.zip), identical bytes to the [pinned source](https://raw.githubusercontent.com/math-qa/math-QA/4f958013c164a40745a5b771dfb005df308deb4a/data/MathQA.zip). SHA256 7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a. No downloaded code or dataset loader executed. No question prose or rationales republished.

Source-only eligibility is 3–6 distinct digit values (at most 999999), excluding recognized fraction, decimal, grouped or signed numeral surfaces; exact normalized number-masked text groups deduplicated in source row order and excluded if present in an earlier split. This does not establish semantic independence or identify all number forms. All 37,297 source rows reviewed for question-only grouping (the JSON decoder necessarily loads complete records, but the test loop accesses only `Problem`, never labels, rationales, formulas or options). The archive members are pinned by digest and exact uncompressed length.

| Source split | Raw rows | Distinct eligible groups after earlier-split exclusion |
| --- | ---: | ---: |
| Train | 29,837 | 4,791 |
| Dev | 4,475 | 373 |
| Test | 2,985 | 256 |

256 test question-only groups are available (137 with 3 values, 71 with 4, 33 with 5, 15 with 6). Their row IDs and question/template digests are in [source-audit.json](source-audit.json).

Development evidence inspection of the 373 distinct groups finds:

| Explicit-source screening outcome | Groups |
| --- | ---: |
| Not a one-operation literal formula in add/subtract/multiply/divide | 357 |
| Not two distinct explicit question values | 1 |
| No matching surface of the form integer operator integer equals integer | 11 |
| One such operand/operator binding agrees with annotated formula | 2 |
| One such binding disagrees with annotated formula | 2 |

The proposed single-binary explanation parser lacks useful coverage: only two of 373 match the textual formula annotation. This is a narrow pattern preflight, not a truth or arithmetic check; it does not validate the right-hand side or surrounding prose. Conflicting bindings occur even within the small explicit surface. The original annotation protocol requires matching the correct answer to submit a formula, so formula and final answer are related rather than independent causal judgments. Do not call a formula an authoritative semantically faithful explanation solely because its answer executes.

Three targeted tests pass (masked grouping, numeral exclusions, differing or ambiguous explicit evidence); repeat source audit is byte-identical. No fit, test labels, held-out scoring, or performance gate. Do not proceed with a held-out sample of this simple rationale parser.

## Reproduce

```sh
curl -fsSL https://raw.githubusercontent.com/math-qa/math-QA/4f958013c164a40745a5b771dfb005df308deb4a/data/MathQA.zip -o /tmp/mathqa.zip
python tools/x508_preflight.py /tmp/mathqa.zip /tmp/source-audit.json
cmp /tmp/source-audit.json runs/X508-source-preflight-001/source-audit.json
python -m unittest discover -s tests -p test_x508_preflight.py -v
```

## Next action

Do not relax the coverage problem by opening test annotations to find favorable examples. A meaningful new design would parse the publisher's explicitly typed multi-operation DAG, validate input-address and constant semantics against its independent literal annotation and answer choice, then compare a question-only proposal arm and evidence-assisted arm. Treat both annotations as related, not as proof of natural-language entailment. For revision and omission tests derive read closure from the same typed AST and validate it against a separately written evaluator (see the [00:00 scan](../../docs/research-scans/2026-12-30-0000.md)); these are synthetic controls. First qualify the multi-step operator subset against development annotations and record unsupported reasons. If original source annotation semantics are inadequate, choose a fresh source with explicit independently auditable derivations or a real typed report task; keep the source-only test manifest untouched.
