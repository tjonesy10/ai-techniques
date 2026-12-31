# X574: source-origin leakage in candidate sense inventories

The [protocol](../../docs/grainwic-inventory-audit.md) was frozen locally
in ac5ab6a at 07:00:53 UTC, before acquisition, and published as
[7a685c6](https://github.com/tjonesy10/ai-techniques/commit/7a685c60ccd0c47f54add86e86328f3fe6464b09)
before this result publication. Publication of the freeze followed
local acquisition; the preregistration is timestamped locally.
The [GrainWiC paper](https://arxiv.org/html/2609.20593v1) explicitly
constructs its fine-grained examples from WordNet 3.1. We obtained the
original [WordNet archive](https://wordnetcode.princeton.edu/wn3.1.dict.tar.gz),
16,358,468 bytes, SHA256
3f7d8be8ef6ecc7167d39b10d66954ec734280b5bdcd57f7d9eafe429d11c22a.
WordNet 3.1 Copyright 2011 Princeton University: member headers contain
the license; [license reference](https://wordnet.princeton.edu/license-and-commercial-use).
No raw copyrighted text redistributed. No code from the archive executed.

| Diagnostic (32 already-used qualification pairs) | Count |
|---|---:|
| Complete noun/verb inventory found | 32/32 |
| Candidate record occurrences | 256 |
| Candidates per row | 1–28 (two rows have one) |
| Sentences exactly matching one quoted candidate example | **64/64** |
| Sentences matching more than one quoted candidate | 0/64 |
| Full candidate gloss contains normalized sentence | 64/64 |
| Definition-only prefix contains normalized sentence | 0/64 |
| Both sentences exposed by full gloss | 32/32 |

A direct exact-text lookup can identify one candidate per sentence
without understanding the sentence. This is not a score against gold:
no gold sense definitions or labels used, and we did not derive
same/different predictions. Do not treat full-gloss assistance on this
dataset as evidence that a model reasoned about lexical meaning.
Removing explicitly quoted examples removes the detected exact
token exposure in this small cohort; it cannot establish independence,
eliminate paraphrases, or remove pretraining memorization. No sense
authority follows from a complete menu.

Six integrity gates passed. Separate code scans the entire noun/verb
data files rather than relying on the production index offsets, checks
candidate membership against index.sense, independently recounts all
sentence matches and rejects four modified receipts. Same agent,
independent computation, not an independent human review. Reversal
reproduces the 32 row receipts exactly. CPU 0.663/0.556 s (forward/reverse),
1.158 s separate audit; cumulative child RSS peaks 59,676/59,676/70,452
KiB. The timing records predate the equivalent comparator refactoring
that explicitly rejects mutants; rerun of the audit passed. Acquisition
wall time not independently timed. No model run, heldout use, power
measurement, or efficiency adoption.

**Decision:** do not provide WordNet full glosses to Dory on GrainWiC.
Definition-only restricted comparison could be a shared-origin
diagnostic, but the next genuine competence gate should instead use
independently annotated contexts not drawn from the candidate lexicon,
with versioned sense IDs and no quoted evaluation examples. This is
also a useful pattern for any retrieval-augmented benchmark: audit
candidate source against target inputs before measuring generation.

## Reproduction

```sh
mkdir -p /tmp/x574
curl -fsSL https://wordnetcode.princeton.edu/wn3.1.dict.tar.gz -o /tmp/x574/wn.tar.gz
curl -fsSL https://huggingface.co/datasets/cardiffnlp/GrainWiC/resolve/c0eae8a9555a11cba7c6c9fa6420ce21876cc7de/data/fine_grained/test.jsonl -o /tmp/x574/fine.jsonl
python3 -m tools.x574_inventory /tmp/x574/fine.jsonl /tmp/x574/wn.tar.gz /tmp/x574/forward.json
python3 -m tools.x574_inventory /tmp/x574/fine.jsonl /tmp/x574/wn.tar.gz /tmp/x574/reverse.json --reverse
python3 -m tools.audit_x574 /tmp/x574/fine.jsonl /tmp/x574/wn.tar.gz /tmp/x574/forward.json /tmp/x574/reverse.json
python3 -m unittest discover -s tests -p test_x574_inventory.py -v
```

Repository checks: all seven offline validators/build checks passed,
`git diff --check` passed, and full suite 701 tests (700 passed, one
skipped) after pinned dependency installation. An earlier suite started
before installation completed failed on missing imports; no outcome
changes were made to resolve that setup race.
