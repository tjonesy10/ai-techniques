# X489 — public source-grounded contract revisions

**Six frozen functional gates passed.** A typed ledger retained all 35 approved final contracts (119/119 slots). First-assignment-only retained 30/35; latest-turn-only 15/35. Both baselines had a path violation on every one of the five source families, despite succeeding on the direct typed condition. The ledger rejected all 210 injected envelope/field errors. This is a **source-grounded typed replay diagnostic**, not proof of correct natural-language interpretation or a new coding-agent result.

[Protocol](../../docs/wsp-public-contract-path-protocol.md) · [Source pins](../../fixtures/x489/sources.json) · [Prose histories](../../fixtures/x489/histories.json) · [Audit](audit.json) · [Raw receipts](receipts.json.gz).

## Real source behavior

The primary paper [SpecPath](https://arxiv.org/abs/2608.09799v1) cites five PR-derived families. alphaXiv returned no linked implementation or reproduction. We independently read the five merged PR descriptions, selected source changes and test changes through GitHub's public PR API. The source manifest binds the PR base/head/merge IDs, changed file paths, Git blob IDs and SHA-256 of selected diff text. License entries are publisher metadata only; no upstream source or tests are vendored or executed. For the four non-SBSim families, the evidence is a manual scope review of PR text and source/test changes, not an upstream test run. The following are narrow behavioral summaries:

| Source PR | Covered slice | Excluded |
|---|---|---|
| [Tracecat #1245](https://github.com/TracecatHQ/tracecat/pull/1245) | Required lookup raises, optional gets fallback, populated value wins | Empty string behavior, integrations, live credentials |
| [Google SBSim #113](https://github.com/google/sbsim/pull/113) | Day/hour bounds and numeric mapping under assertion modes | Coordinate regex, all other changed functions |
| [NeMo #513](https://github.com/NVIDIA/NeMo-Agent-Toolkit/pull/513) | Incompatible invoke/stream output types raise, matching type unchanged, explicitly forgiving method remains | Input type conversion and broader workflows |
| [Kedro #4958](https://github.com/kedro-org/kedro/pull/4958) | Explicit dataset wins over duplicate config, removes conflicting entry, replacement clears stale metadata, unrelated config retained | Save-version management, all other catalog behavior |
| [pytest-odoo #86](https://github.com/OCA/pytest-odoo/pull/86) | Modern standard subtest/run restoration, legacy missing import no-op | Actual Odoo/pytest runtime integration |

The SBSim exact pinned base and head files were downloaded as data, checked against both SHA-256 values (head Git blob also matched the published PR file), parsed, and only the two reviewed normalization bodies were interpreted with a restricted pure arithmetic/guard evaluator. The independent oracle computes the result directly from the specified integer intervals (0–6 and 0–23). 704 bounded source observations matched. For 145 invalid inputs per source/mode, the base raised AssertionError with assertions enabled and returned out-of-range numeric values with assertions disabled; head raised ValueError in both modes. The 31 valid inputs per mode retained the same numeric normalization in both versions. This demonstrates a real changed behavior including the previously missed optimized-mode path, not just the code diff. Neither file was imported or executed. The evaluator models the reviewed Python subset, never invokes exception-message interpolation or external names, and does not establish equivalence outside the tested integer range or package context.

## Contract replay

| Arm | Complete contracts | Correct slots | Wrong slots | Missing slots | Families with a path violation (direct success) |
|---|---:|---:|---:|---:|---:|
| First assignment | 30/35 | 102 | 17 | 0 | 5/5 |
| Latest assignments | 15/35 | 71 | 0 | 48 | 5/5 |
| Exact scoped ledger | 35/35 | 119 | 0 | 0 | 0/5 |

The fixture authors created seven counterfactual paths per family, not actual historical PR discussions. The typed input and target were constructed together from source review (not independently human-annotated). This is a test of deterministic application given correct typed atoms, not an evaluation of their acquisition. A separate audit re-counts every slot, path, and literal source-probe outcome without importing the candidate, checks all reported negative controls, and compares the full result digest on repeat: `34c73301907fe299c633c1007ab8da5ebd1a955d5dcd66f518955df6ad1348fd`. It does not re-execute the mutated input cases independently. The six invalid typed controls on each history cover source/scope substitution, sequence corruption, unknown key, wrong prior value and malformed field; two source digest corruptions and an unsupported AST also fail. A well-formed but semantically wrong approved event or truncated complete-looking suffix can still be accepted: sequence and source pin checks are not message authenticity, completeness or intent verification. Integrate X488-style complete event commitments at that boundary. No model was run, no actual external effect, no paid compute, no energy estimate.

Full process CPU/wall seconds: primary 0.176/0.176, repeat 0.174/0.182, audit 0.256/0.256; primary and repeat peak RSS 12,392 KiB. PR review and network fetches were not timed. See [score](score.json); costs are not attributable to a neural model.

## Reproduce

Download just the two pinned source files to an isolated directory; the checker verifies their hashes before parsing. Do not install or execute the upstream package.

```sh
mkdir -p /tmp/x489-source
curl -fL https://raw.githubusercontent.com/google/sbsim/c23069131e841a08d41102330eecde452861bcc6/smart_control/utils/conversion_utils.py -o /tmp/x489-source/base.py.txt
curl -fL https://raw.githubusercontent.com/google/sbsim/74f27f6b79bcb67db1e49c6e9825a971d0ad8fba/smart_control/utils/conversion_utils.py -o /tmp/x489-source/head.py.txt
python3 tools/x489_contract_path.py /tmp/x489-source > /tmp/x489-primary.json
python3 tools/x489_contract_path.py /tmp/x489-source > /tmp/x489-repeat.json
python3 tools/audit_x489_contract_path.py /tmp/x489-primary.json /tmp/x489-repeat.json
```

Next: freeze an actual Dory/Inkling constrained **prose-only** contract-resolution run. The visible histories are separate from typed events and reference; never expose either oracle to the model. Randomize option order independently of truth (the manifest stores previous then current by construction, so preserving that order in the prompt leaks labels). Include direct competence, equivalent paths, and novel contrary contracts or unsupported scope as negative controls. Compare full-history model, last-turn, and explicit typed ledger only as distinct information boundaries, with actual CPU and budget. Do not claim a model can acquire source semantics merely because a deterministic replay works.
