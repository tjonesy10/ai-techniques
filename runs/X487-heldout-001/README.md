# X487 — authoritative clause and counterexample clarification

**Five of six gates.** A complete authoritative equivalence test rejected hidden exceptions that both typed clauses and adaptive membership queries missed. Naive counterexample-guided search was inefficient and failed the coverage threshold. There is no learned language-acquisition claim: the independent source owner is simulated, knows each determinate rule and can check a finite 30-row domain.

[Protocol](../../docs/wsp-contract-clarification-protocol.md) · [Scores](score.json) · [Audit](audit.json) · [Receipts](receipts.json.gz).

Three fresh seeds, 120 histories and two revisions; 96 ordinary rules and 48 hidden exception, 48 XOR, 24 unknown, 24 unresolved conflict. Candidate family 330 syntactic rules, 328 distinct masks. Stale/wrong initial implementation hypotheses are never source evidence.

| Acquisition | Correct | Wrong | Hold | Interactions | Row checks | Interactions / correct | Row checks / correct |
|---|---:|---:|---:|---:|---:|---:|---:|
| Blind implementation | 0 | 240 | 0 | 0 | 0 | — | — |
| Four typed clauses | 96 | 48 | 96 | 960 | 0 | 10.00 | 0.00 |
| Passive 4 | 0 | 1 | 239 | 816 | 816 | — | — |
| Passive 8 | 6 | 9 | 225 | 1499 | 1499 | 249.83 | 249.83 |
| Adaptive 4 | 0 | 0 | 240 | 816 | 816 | — | — |
| Adaptive 8 | 50 | 61 | 129 | 1570 | 1570 | 31.40 | 31.40 |
| Clauses + exact equivalence | 96 | 0 | 144 | 1104 | 3609 | 11.50 | 37.59 |
| Counterexample-guided (8) | 34 | 0 | 206 | 1363 | 8854 | 40.09 | 260.41 |
| Complete membership scan | 96 | 0 | 144 | 5808 | 5808 | 60.50 | 60.50 |

Adaptive8 correctly releases 50/96 ordinary (vs six passive), but wrongly releases 29 hidden exception and 32 XOR cases. Uniqueness within a misspecified family is not source equivalence. Clause-only releases all 48 exception cases incorrectly (20 false accept and 28 false reject cells). Clauses + equivalence preserves all 96 good rules, rejects all 144 remaining, saving 81.0% owner interactions and 37.9% source row checks versus complete membership. This comparison charges 4 clause queries each, but not simulated human time to formulate them; row-check count excludes slot recall. A real source may lack a determinate rule or finite-domain exhaustive evaluator. Counterexample-guided search with smallest surviving mask and first mismatching row holds 62 valid rules, consumes 8,854 row checks for only 34 successes, and fails gate 4 despite no wrong. No economic claims beyond these synthetic interaction and row counts.

Independent audit verified 2,160 outcome records, 13,936 query answers/visit counts, all 832 receipt mutations/revision mismatches denied (624 clause-checked, 208 CEGIS), repeat digest exact `f3cc27b98c28931d2b1dd69d46db9f101bbeaf9a8e7209c0cbc892ca0bf046d4`. Primary/repeat/audit CPU 0.993/1.123/2.761 s; peak RSS 16,128/15,872/17,360 KiB. Receipt checks are a local integrity example, not cryptographic authorization against malicious systems. No external effects, no model inference, no power measurement. Exact finite-domain verification remains mandatory if authority can provide it.

Reproduce:
```sh
python3 tools/x487_clarify.py /tmp/x487
python3 tools/x487_clarify.py /tmp/x487-repeat
python3 tools/audit_x487_clarify.py /tmp/x487 /tmp/x487-repeat
```

Next: source-side checks that avoid full rescans using verified incremental change certificates (not unchanged cached membership alone); compare against full scan, include hidden exceptions and revoked source revisions. For language acquisition, test independent clause evidence against genuine independently authored contracts, not self-consensus or generated target shape.
