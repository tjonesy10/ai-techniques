# X575: independent discourse sense-menu admission

[Protocol](../../docs/wsd-source-admission.md) frozen locally as
6a3ae8e before data acquisition; published as
[ecc32a2](https://github.com/tjonesy10/ai-techniques/commit/ecc32a29c02edad8ea4ce0bb857d87cad0f52193)
after the local initial measurement and before results publication.
Maru et al. [ACL 2022 §5 and Appendix A](https://aclanthology.org/2022.acl-long.324.pdf)
describe 42D as individually annotated BNC contexts rather than
examples created from a dictionary. Their second-rater raw agreement
is 79.6%; 42D excludes first senses and SemCor-seen senses (selection
bias against a first-sense baseline). ALLamended revises four older
all-words corpora and is not a secret benchmark.

Source [publisher revision](https://github.com/SapienzaNLP/wsd-hard-benchmark/tree/74ff055519b3c426330df9974a6603a0e638a3db)
CC BY-NC 4.0; BNC fragment terms as reported by authors (footnote 11).
Use for noncommercial research only, no source text redistribution.
WordNet 3.0 dictionary copyright 2006 Princeton University; license
header verified. XML and license lengths and blob hashes matched
the independently fetched [GitHub tree](https://api.github.com/repos/SapienzaNLP/wsd-hard-benchmark/git/trees/74ff055519b3c426330df9974a6603a0e638a3db?recursive=1).
A partial clone/tree query also listed metadata, including gold paths;
no gold content opened, parsed, scored, or supplied to the model.
Only metadata and aggregate receipts are published.

| Source (noun/verb targets) | ALLamended | 42D |
|---|---:|---:|
| All instances | 4,917 | 370 |
| Noun/verb instances | 4,051 | 308 |
| Complete polysemous menus | 4,051 | 308 |
| Exact full-gloss exposure | 1 | 0 |
| Exact definition-prefix exposure | 0 | 0 |
| Candidate rows passing conservative filter | 4,050 | 308 |
| XML document IDs | **23** | 28 |
| Distinct normalized sentences | 1,035 | 232 |

There are zero exact normalized sentence hashes shared by these
two sources. 1,642 distinct lemma/POS menus agree between byte
offsets/index, sense-key index and a full dictionary scan. The
independent Expat parser and separate whole-dictionary scan reproduce
the aggregate receipt and menu digest; five corrupted receipt or XML
controls rejected. Forward/reverse exact. No scores or sense labels.

**Admission fails**: the frozen 32 distinct-document qualification
requirement is structurally impossible with ALLamended's 23 document
IDs. Five of six gates hold (pin, structure, inventory, exposure,
audit); the cohort gate fails. No selected cohort and no evaluation.
Do not quietly split a document into fake independent sources.
The next useful step is to freeze a smaller new development-only
qualification protocol (e.g., 16 genuinely separate document IDs,
one per lemma, with a fixed threshold and two answer orders), leaving
42D as an unused challenge; or choose a new independently annotated
source with more documents. The labels remain unopened, so neither
would tune against scores. Exact overlap audit is not proof of
semantic independence or training decontamination. No power claim.

## Reproduce

```sh
mkdir -p /tmp/x575
base=https://raw.githubusercontent.com/SapienzaNLP/wsd-hard-benchmark/74ff055519b3c426330df9974a6603a0e638a3db
curl -fsSL "$base/LICENSE.txt" -o /tmp/x575/LICENSE.txt
for n in ALLamended 42D; do
  curl -fsSL "$base/wsd_hard_benchmark/$n/$n.data.xml" -o "/tmp/x575/$n.data.xml"
done
curl -fsSL https://wordnetcode.princeton.edu/3.0/WNdb-3.0.tar.gz -o /tmp/x575/wn.tar.gz
python3 -m tools.x575_wsd_admission /tmp/x575 /tmp/x575/forward.json
python3 -m tools.x575_wsd_admission /tmp/x575 /tmp/x575/reverse.json --reverse
python3 -m tools.audit_x575 /tmp/x575 /tmp/x575/forward.json /tmp/x575/reverse.json
python3 -m unittest discover -s tests -p test_x575_wsd_admission.py -v
```

[Exact input identities and receipts](forward.json),
[separate recount](audit.json), [measured CPU/wall/RSS](timing.json).
Acquisition wall time not separately measured. No model, training,
autonomous semantic decision or economic claim.

Timing was recorded before adding the observed-identity pins to the
loader. After adding the SHA256 preflight, replay matched the retained
forward receipt byte-for-byte. The independently returned Git tree
matched all three publisher blobs and lengths; the dictionary's
observed SHA256 is pinned for replay.

Repository verification: seven validators/build checks and
`git diff --check` passed. Full offline suite: 703 tests (702 passed,
one skipped), including the two new parser/identity tests.
