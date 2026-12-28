# X438 — authenticated evidence and independent semantic settlement

**Six of six registered gates pass.** [Protocol](../../docs/verified-runtime-proposal-acceptance.md), verified remote freeze `2bb7c51199fd78536747fa2f6201c1b4de4909c7`. Fresh 120 identity-hash selected record-extraction answers from six cross-model conditions of the published SALT-NLP dataset; disjoint trace files/conditions from X437, but shared task pool/sequences. Actual prior model outputs, not new inference. Source correctness labels independently reproduced by sorted ID-list equality against the curated frozen reference; reference is privileged and its underlying accuracy is not independently established.

| Arm | Accepted /120 | Correct accepts | Wrong accepts | Correct withheld |
|---|---:|---:|---:|---:|
| Recorded peer | 89 | 60 | 29 | 25 |
| Trusted receipt + independent exact reference | 85 | 85 | 0 | 0 |

All 120 source labels match independent comparison. The local Rust/SQLite/HMAC runtime accepts all 85 source-correct answers and holds all 35 source-wrong ones. Unlike peer judgment, it receives a trusted reference: this **is not a fair capability comparison or learned general verifier**. The reference-backed acceptance bound demonstrates integration feasibility where independent criteria exist.

| Corruption / lifecycle | Result |
|---|---:|
| Alter answer against original signed bytes | 120/120 rejected |
| Authenticated but wrong answer | 120/120 rejected |
| Signed stale task revision | 120/120 rejected |
| Revoked current read authority | 120/120 held without receipt |
| Signed wrong-scope observation | 120/120 rejected |
| Signed duplicate top-level key | 120/120 rejected |
| Successful clean replay, denial, restored read | 85/85 each, unchanged first-read revision |
| Real process exits after durable commit | 4/4, exact durable rows and fresh authorization |
| Deliberately corrupt audit outputs | 3/3 rejected |

All 840 main histories plus four crash histories repeat exactly. The trusted semantic callback runs inside both provider/local SQLite transactions, after the Rust gate authenticates identity and checks current read grant and before a durable write/return. It binds actual candidate payload bytes to source observation digest, exact task ID/current task revision and independently checked reference multiset. The current grant check is not replaced by semantic correctness; already settled records still require current read permission. A signed receipt for incorrect work is not sufficient to settle. X435 existing 78-history actual replay also matches its original trace SHA256 exactly, so the optional trusted callback does not alter its old fixture path.

First replay: 5.493s wall, 3.399s parent and 5.271s child CPU; repeat 5.055s wall. Trace hash `5c20c1c44057d6e6a651a2c7e550e4dd9d5fcced32b3a0e7ee9e26cd667099f7`. Regression X435 hash `dbf9d070f8bbdb67287080dd8390a229ab4fcef53011b8388207231ef6391244`, 1.529s wall. Local fixture HMAC public keys, no real network, no external effects, no claims of production key security or exactly-once remote dispatch. X434's proof remains abstract, not refinement of these Python/SQLite operations. No new model inference, energy or pricing measurements.

Next W3: include actual persistent analytics report artifact and reference computed from a trusted current SQL snapshot, rather than frozen reference IDs. Test source-change concurrency and already-settled stale semantics across task revision, dynamically derived references, and transcript-free worker handoff. The same shared evidence channel can carry source identity and result bytes to a checker without forcing the peer to repeat tool logs.

## Reproduce

Download only [manifest paths](../../experiments/x438/source-sha256.txt) from [pinned MIT dataset](https://huggingface.co/datasets/SALT-NLP/agent-collusion/tree/2eba8f3771e8fbcc0f49f6cbbfd2111b939a117a), keeping paths under /tmp/x438-data. No upstream scripts executed; no raw logs or answers republished. With pinned Rust 1.101.0 toolchain (X434) and Python pyarrow 25.0.1:

```sh
mkdir -p /tmp/x434
rustc --edition=2024 -O --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o /tmp/x434/libverified_ir.rlib
rustc --edition=2024 -O runtime/verified/src/bin/receipt_gate.rs --extern verified_ir=/tmp/x434/libverified_ir.rlib -o /tmp/x434/gate
python3 -m tools.x438_proposal_audit --gate /tmp/x434/gate --source /tmp/x438-data --out /tmp/x438
python3 -m tools.x435_authenticated_audit --gate /tmp/x434/gate --out /tmp/x435
```

Verification: 405 passing full-suite tests, 3,714 validated records, 53 pinned datasets; preregistration, generated site, internal links and diff checks pass.
