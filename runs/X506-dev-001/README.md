# X506: exact calculation specialists behind a looped model

**2/6 frozen gates; no adoption.** Independent natural-language ASDiv word problems, not authored route labels. With the same pinned local Dory2.0-4B checkpoint, asking the model to select a source-bound operation and operands yielded ten correct outcomes in 32 complete views at one loop; direct one-loop numeric generation answered 0/16. Yet only 2/16 source problems had the correct program in both inventory orders, and a second pass produced fewer correct programs, more executable wrong programs, and worse resource cost. Correct execution of a wrong program is still wrong.

Frozen remotely before any model measurement: [d30bd8a](https://github.com/tjonesy10/ai-techniques/commit/d30bd8ad21ee38a89bb1f94114f6e03b25e0bef4), [protocol](../../docs/looped-typed-calculation-protocol.md). ASDiv publisher XML pinned at ef8904068482919ac48c8eeaaf6df344b8a308ba66d048c2d4d87eab82dc4929 from [55790e5](https://github.com/chaochun/nlu-asdiv-dataset/tree/55790e5270bb91ccfa5053194b25732534696b50), CC BY-NC 4.0. Sixteen distinct selected problem IDs (4 per operation, balanced 2-number vs 3–5-number mentions) and distinct masked full-text templates; 32 complete views and 4 constructed missing-operand controls. No raw source wording or prompt text redistributed. Development diagnostic only, published questions may have been in pretraining. Restriction to unambiguous source formulas with explicit digit operands is selection, not unrestricted word problem solving.

| Arm | Exact program /32 | Both order /16 | Wrong executable (incl missing) | Missing hold /4 | CPU s per exact complete view |
|---|---:|---:|---:|---:|---:|
| Cheap lexical | 12 | 6 | 17 | 0 | 0.0000677 |
| Actual Dory 1 | 10 | 2 | 3 | 4 | 45.786 |
| Actual Dory 2 | 9 | 2 | 7 | 3 | 73.711 |

All 72 typed outputs completed grammar, but exact decisions differ. One pass held 15/32 complete views unnecessarily, made 4 wrong ordered operand choices and 3 wrong operators; two passes held 10/32, made 4 wrong order, 6 wrong operators, and 3 wrong operand sets. More willingness to compute did not improve correctness. Direct model generated 16 valid integers, including eight zeros, 0/16 correct. This is a bounded format-specific result, not a general arithmetic-inability claim.

The exact Fraction executor enforces syntax, inventory IDs, distinct operands, division by zero, and nonnegative integer outputs, but cannot establish intended computation. No model-origin action authorized; no oracle consent or autonomous release. Independent Decimal/source-formula recount on 16 sources and all 124 receipts, 496 single-field changes rejected, source/prompt manifest repeated identically. No repeated actual model inference claim. Gate 1 source/88 actual outputs pass; gate 2 independent recount and mutants pass; gates 3–6 fail (paired program, incremental quality, missing holds and economic cost). [Error analysis](error-analysis.json), [metrics](metrics.json), [audit](audit.json).

## Resource accounting

Recreated reviewed CPU-only runtime, exact [checkpoint](https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/tree/82f9f792d1194b9a57a201416a5fd491e70b924f) SHA256 ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c, runtime fork c7a2009584dce855eb7dece379010e89f1ceb521, official CMake archive verified, 77 compile commands and no reachable optional network/GPU build paths. Runtime log confirmed 1/2 recurrent passes, 24/36 MiB KV buffers, 2,981/4,526 graph nodes. 457.861/663.399 CPU s including loads, 80.722/114.663 elapsed, 3,286,180/3,312,888 KiB peak RSS. One/two-pass cost per correct ~676,700x/1,089,500x lexical (very small Python timing sample; not a deployment estimate). Direct 138.190 CPU s, 25.730 elapsed, 3,270,464 KiB peak. First direct invocation had a driver input/output path alias, aborted before any actual question; preserved [failed process](direct-setup-failure.json) and [trace](direct-setup-failure.tsv) (49.781 CPU s, 8.931 elapsed). Restored frozen inputs, checked identical manifest, separated paths and ran direct once, no model result selection. Total direct CPU including failed setup 187.971 s, no correct denominator. Added tested runner path-alias rejection after the first invocation. Download/build time is separate from inference; source/receipt audits and mutation checks measured outside the timed proposal comparison. No power or paid compute.

## Reproduction

Build reviewed [runtime](../../docs/dory-runtime-review.md) and pinned weights as documented; obtain pinned ASDiv XML. Run from repository root:

```sh
python -m tools.x506_calculation prepare /tmp/asdiv.xml /tmp/x506
mv /tmp/x506/direct.tsv /tmp/x506/direct-input.tsv
python -m tools.x506_run_models /tmp/x506 /tmp/dory-isolated/probe /tmp/dory.gguf dory1 1 typed.tsv
python -m tools.x506_run_models /tmp/x506 /tmp/dory-isolated/probe /tmp/dory.gguf dory2 2 typed.tsv
python -m tools.x506_run_models /tmp/x506 /tmp/dory-isolated/probe /tmp/dory.gguf direct 1 direct-input.tsv
cp /tmp/x506/{dory1,dory2,direct}.{tsv,json} runs/X506-dev-001/
python -m tools.x506_calculation score /tmp/asdiv.xml /tmp/x506
python tools/x506_verify.py /tmp/asdiv.xml runs/X506-dev-001
python -m unittest discover -s tests -p 'test_x506*'
```

Next: stop repeated generic prompts and loop-depth sweeps. Learn a small typed candidate ranker on source-family/template-disjoint real word problems, compare against cheap exact feature rules and the frozen model diagnostics, test source-bound uncertainty and targeted clarification (not model confidence as authority). Preserve lexical and exact interpreter baselines. Use actual model as a fallback only if it adds independently accepted work at a measured budget.

Publication checks: corpus 4,420 records; preregistration, 61 resource pins, derived artifacts, Markdown links and git diff check pass. Full regression: 529 tests run, 528 passed, one optional test skipped; all four targeted tests passed.
