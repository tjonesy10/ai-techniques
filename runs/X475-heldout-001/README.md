# X475: exact predicate and argument binding on COGS

**Result:** 5/6 frozen gates, no adoption. A compact train-only semantic template cascade is a useful baseline, but does not deliver compositional structural transfer. It is not a neural model and does not establish unrestricted language understanding.

| Arm | Exact / 21,000 | Held | Wrong |
|---|---:|---:|---:|
| Pooled typed pattern | 8,958 | 11,985 | 57 |
| Verb-specific pattern | 3,133 | 17,867 | 0 |
| Conditional cascade | 9,657 | 11,286 | 57 |

Cascade reference agreement 45.99% overall; 99.41% of 9,714 released, with 57 wrong despite singleton compatibility. Lexical 9,657/18,000 (53.65%); structural 0/3,000 (all held). Notably active→passive 999/1,000, passive→active 959, PP→DO dative 902, DO→PP dative 900. Five primitive-to-composition cohorts all held; unseen verb-role transfers are much weaker (244, 179, 189 exact; 13, 21, 21 wrong respectively). Current training-only dictionary omits primitives whose isolated labels lack a sentence-position anchor. The next repair is to support those typed primitives explicitly and induce local composable grammar rather than grow whole-sentence templates. Treat these gen rows as already seen; freeze fresh source-disjoint transfer after any changes.

All 21,000 official generalization rows preserved. Independent token-stream parser/index reproduced all receipt digests and classifications. Full-form metric detects 9,657 predicate changes, 9,657 role changes and 8,481 argument swaps on exact references. These are changes to the scored forms, not evidence of adversarial robustness or independent source truth. Complete report SHA256 33f426f06656e581f5a1a3e96f155516ed34206a5377003620d1516e1492e13e, repeat byte identical. Original logical-form token positions preserved, conjunct order ignored. No raw data committed. COGS is grammar-generated, not human-authored unconstrained natural language.

Train 24,155 rows; unique lexicon 668, 1,416 pooled key sets, 7,906 verb-specific key sets. CPU 2.487s for full training/indexing/all three arms (fit 1.436s), 108,856 KiB RSS; repeat 2.498s/108,996 KiB. Independent audit 2.743s/126,988 KiB. Data acquisition about 2.03s elapsed after freeze; train/dev acquisition before freeze. No per-arm timing comparison, actual neural inference, or power measurements. Initial GNU time wrapper absent; audit rerun using Python process_time and getrusage under same cap and unchanged audit logic. No measurement discarded from scoring.

Reproduce: download only pinned raw train/dev/gen TSV files from [COGS commit](https://github.com/najoungkim/COGS/tree/165a7b669eade971fa47bf568a2e51925360fed8/data); hashes in [protocol](../../docs/wsp-cogs-binding-protocol.md) and score.json. Source license MIT. Commands (from repo root):

```sh
python3 tools/x475_cogs_binding.py /tmp/cogs/train.tsv /tmp/cogs/gen.tsv /tmp/cogs/gen-report.json /tmp/cogs/timing.json
python3 tools/audit_x475_cogs_binding.py /tmp/cogs/train.tsv /tmp/cogs/gen.tsv /tmp/cogs/gen-report.json /tmp/cogs/audit.json
python3 tools/x475_cogs_binding.py /tmp/cogs/train.tsv /tmp/cogs/gen.tsv /tmp/cogs/gen-repeat.json /tmp/cogs/repeat-timing.json
cmp /tmp/cogs/gen-report.json /tmp/cogs/gen-repeat.json
PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_wsp_cogs_binding.py'
```

Gates 1–4 and 6 pass; gate 5 fails both lexical and structural thresholds. The exact code baseline is intentionally simple; compiled neural state cannot repair a missing or wrong semantic interpretation. Future experiments must distinguish front-end meaning from exact compiled execution, using new held-out evidence and measuring both costs.
