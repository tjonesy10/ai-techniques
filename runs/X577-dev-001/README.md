# X577: Actual Dory binary discourse competence

[Preregistered protocol](../../docs/wsd-dory-gate.md), local commit
517642b before inference, published as 599c6863ec35552373ceb3349fabd63682755fb7.
The 16 development rows and both definition-only prompt hashes exactly
reproduced [X576](../X576-dev-001/README.md). No raw source text, gold keys
or unrestricted token text redistributed. No 42D labels or inference.

| Arm | Both orders correct /16 | View 0 / view 1 | Literal A count by view | Stable wrong | Unstable |
|---|---:|---:|---:|---:|---:|
| First sense |14|14 /14|16 /0|2|0|
| Lexical overlap |9|9 /9|not measured|7|0|
| Dory one loop |9|12 /10|14 /6|3|4|
| Dory two loops |9|12 /10|14 /6|3|4|

All 64 actual restricted A/B predictions completed. The separate
raw-record audit agrees and rejects five corruptions. All six integrity
gates pass, but neither depth achieves the fixed 16/16 competence gate
(12/16 minimum plus at least two above the first-sense control).
Order changes only the options, unlike X573's joint swap; four unstable
items at each depth; four of 32 view decisions changed across depths. No claim that a different prompt or backend would
fail, and no assertion of independence from pretraining.

One-loop total 635.332 CPU s, 112.321 wall s, peak child RSS 3,253,632
KiB; two-loop 690.509 CPU s, 120.422 wall s, peak child RSS 3,279,392
KiB. CPU per both-correct 70.59 vs 76.72 s (+8.7%); setup includes
model load per batch. Weight restore 166.574 wall s, runtime build
108.377 wall s; dependency install, failed and successful probe link
timing unavailable separately. No quality-matched efficiency edge or
whole-system power claim. First sense is a strong but biased small
development baseline; rare-sense coverage needs a separate protocol.

## Reproduce

From repo root retrieve the exact pinned source XML (ALLamended and
42D only for exposure check), license and WordNet 3.0 archive as in
[X575](../X575-dev-001/README.md), into /tmp/x577. Do not retrieve any
42D gold labels.

```sh
python3 -m tools.x576_wsd_cohort prepare /tmp/x577 /tmp/x577/cohort.json
cmp /tmp/x577/cohort.json runs/X576-dev-001/cohort.json
python3 -m tools.rehydrate_cpu_models --workspace /tmp/model577 --backend dory --threads 6
runtime=/tmp/model577/dory/llama.cpp
lib=$runtime/build/bin
g++ -O2 -std=c++17 -I"$runtime/include" -I"$runtime/ggml/include" tools/model_probe_x368.cpp "$lib/libllama.so.1.1.0" "$lib/libggml.so.1.1.1" "$lib/libggml-base.so.1.1.1" -Wl,-rpath,"$lib" -pthread -o /tmp/x577/probe
python3 -m tools.x573_dory_wic execute /tmp/x577 /tmp/model577 /tmp/x577/probe
python3 -m tools.x577_wsd_dory /tmp/x577 /tmp/x577/results.json
python3 -m tools.audit_x577 /tmp/x577 /tmp/x577/results.json /tmp/x577/audit.json
python3 -m unittest tests.test_x577_wsd_dory -v
```

The first attempted -llama link failed; direct versioned paths worked
before inference. Four logs explicitly confirm the requested loop
overrides; hashes and exact derived logit receipts retained. Independent
audit means separately implemented deterministic arithmetic and identity
checks on local raw logs, not independent model inference or a human
judgment. The unit test exercises synthetic audit inputs only.

**Decision:** stop same-cohort depth or prompt tuning; no weight editing
without competence. A fresh rare-sense development source can establish
whether the first-sense baseline masks useful capability; if source
is reserved for assessment, keep it untouched and seek separate
development data. Alternatively progress a typed clarification
interface that does not imply lexical competence.

Repository checks: all seven CONTRIBUTING validators passed; full offline
suite 706 tests (705 passed, one skipped). Targeted synthetic audit passed.
