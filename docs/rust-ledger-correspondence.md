# X400: Rust local ledger correspondence

Port X399's pure local charge semantics using only Rust std. No model inference, paid compute, real external dispatch, persistence or concurrency. Use u64 cap/amount/ID and checked addition; overflow cannot be admitted. In-domain fresh total always representable if it meets cap. Receipts are private to the constructed state; IDs are caller-scoped, not authenticated. Rejection leaves state unchanged.

Freeze implementation and evaluator before compilation/scoring. Pin rustc and rust-std 1.101.0 x86_64-unknown-linux-gnu distribution dated 2026-12-24 and verify SHA256 against official Rust release manifest. Rust compiler SHA256 e4b015cbd2cc8abd44ab79e97f813e9f6053069ef1cb3093829d2f25e1a6baed; std 6114df92459b012144a6cdefd7779549344a115cb145d55541a51cba7719b3b4. Use rustc --edition=2024 -O. No dependency install scripts.

Gates:
1. The 4,536 normal transition lines (1,512 traces) exactly match the frozen X399 actual Lean output SHA256 be8dadd17f59608723d548fa331e0962f6d2e73612099a26ef4409b0d1304a40.
2. Reuse the independent X399 arbitrary-precision reconstruction checker on all normal lines.
3. Compare all 6,144 edge transitions (2,048 traces with four caps, two IDs and four amounts, length three) against a separate Python arbitrary-precision dictionary oracle. Require at least one mathematical overflow rejected, all decisions, totals and reverse-order receipts identical.
4. Reject three deliberate decision, total and receipt corruptions in edge output.
5. Six malformed/out-of-range inputs fail closed with nonzero status and no emitted decision.

No change after observing results; preserve compilation or measurement failure and any subsequent corrections separately. This is executable correspondence on a finite synthetic corpus and a historical digest, not a formal proof of Rust, general equivalence, or safe payment/accounting. Do not infer power, model capability or speed.
