# X478: external controlled-subject binding

**Verdict: five of six gates; no adoption.** The selective adapter does not meet its cross-domain precision and coverage gate. The strongest cheap baseline already recovers nearly all unique annotated targets. This evaluation uses human-authored English, but basic syntax and enhanced reference edges come from source annotations; enhanced annotation was largely or partly automatic. Agreement with a heuristic-generated target cannot prove genuinely understood controller meaning.

Frozen protocol: [X478](../../docs/wsp-ud-binding-protocol.md). Freeze commit in `freeze`; test sources fetched only afterward. [Machine-readable aggregate results](score.json) and [preregistration](preregistration.json). Train-only model: 3,086 events, 116 pooled and 751 specific frames. EWT test 363 evaluated events after excluding 128 overlapping sentences; GUM 384 after excluding six. Exclusion applies to exact casefolded token form sequence, not near duplicates or shared document provenance.

| Dataset | Reference unique / absent / multiple | Candidate ceiling |
|---|---:|---:|
| EWT | 303 / 55 / 5 | 294/303 (97.0%) |
| GUM | 320 / 53 / 11 | 320/320 (100%) |

| Dataset / candidate | Exact | Wrong unique | Unverified release | Held | Precision including unverified | Coverage of unique |
|---|---:|---:|---:|---:|---:|---:|
| EWT subject | 211 | 56 | 15 | 81 | 74.8% | 69.6% |
| EWT object first | 292 | 7 | 18 | 46 | 92.1% | 96.4% |
| EWT learned lexical | 265 | 5 | 11 | 82 | 94.3% | 87.5% |
| EWT selective | 100 | 0 | 4 | 259 | 96.2% | 33.0% |
| GUM subject | 250 | 47 | 28 | 59 | 76.9% | 78.1% |
| GUM object first | 320 | 0 | 28 | 36 | 92.0% | 100% |
| GUM learned lexical | 282 | 0 | 22 | 80 | 92.8% | 88.1% |
| GUM selective | 75 | 0 | 6 | 303 | 92.6% | 23.4% |

The independent auditor confirms every one of 747 event records, exact source anchors, legal slots, reference categories and scores; rejects reference replacement, out-of-slot anchor, duplicate and score mutation in both cohorts. Repeated full receipts match hashes byte-for-byte. Unit tests establish basic parsing and proposal invariance when enhanced target changes. This is not independent linguistic adjudication.

Post-hoc descriptive breakdown of unique targets: EWT 195 direct subjects, 71 objects, 18 inherited ancestor subjects, 10 indirect objects, nine missing from candidate slots; GUM 225, 62, 25, eight, zero respectively. This confirms that a same-subject-only interface is insufficient even on these annotations. On GUM the object-first rule matches every uniquely annotated controller; a learned model cannot improve that coverage. Absent/multiple-reference cases remain unresolved, not proven errors in the source text. No threshold retuning or reinterpretation of the primary failure.

EWT fit 1.161 CPU s, eval 0.186 s, full 1.357 s, repeat 1.200 s, audit with corruptions 2.347 s. GUM fit .834 s, eval .237 s, full 1.077 s, repeat 1.194 s, audit 3.413 s. Main peak RSS 58,160 KiB for both. Timings include serialization in total, separate from candidate evaluation; source acquisition excluded, no GPU or measured power. The four arms share a process/fit, so these figures are not per-arm speed comparisons.

Reproduce from pinned repositories below, fetching only inert files, no code. Preserve local files and sentence-level receipts privately; do not commit original sentences or learned tables. GUM is noncommercial; EWT text underlying rights vary. SHA256 of inputs and licenses in score.json.
```sh
mkdir -p /tmp/ud478
for split in train dev test; do
  curl -fsSL "https://raw.githubusercontent.com/UniversalDependencies/UD_English-EWT/c5baffde1e106bcd828c520109eb905bfc3ac06f/en_ewt-ud-$split.conllu" -o "/tmp/ud478/en_ewt-ud-$split.conllu"
done
curl -fsSL https://raw.githubusercontent.com/UniversalDependencies/UD_English-GUM/d650dac3b46abb373c98f23c8568e1044024b992/en_gum-ud-test.conllu -o /tmp/ud478/en_gum-ud-test.conllu
for corpus in ewt gum; do
  python3 tools/x478_ud_binding.py --train /tmp/ud478/en_ewt-ud-train.conllu --dev /tmp/ud478/en_ewt-ud-dev.conllu --eval "/tmp/ud478/en_$corpus-ud-test.conllu" --output "/tmp/ud478/$corpus.json"
  python3 tools/audit_x478_ud_binding.py --train /tmp/ud478/en_ewt-ud-train.conllu --dev /tmp/ud478/en_ewt-ud-dev.conllu --source "/tmp/ud478/en_$corpus-ud-test.conllu" --report "/tmp/ud478/$corpus.json"
done
PYTHONPATH=. python3 -m unittest discover -s tests -p 'test_wsp_ud_binding.py'
```

Do not continue optimizing reference agreement in this semi-automatic dataset. A more useful independent target is dependency-bearing tool call composition with executable semantics, explicit source slots and independent runtime output checks (see [recent looped tool-call work](../../docs/research-scans/2026-12-29-1030.md)) or a genuinely independently adjudicated control/raising corpus. This is a proposal analysis, not a pretrained looped model or weight-edit result.
