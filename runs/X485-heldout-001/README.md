# X485: revision-bound recurrent conditional text specialist

**6/6 functional gates; no economic adoption.** Explicit supplied rule contracts compile to identical FP32/FP16 recurrent execution on this synthetic scope. An artifact bound to the current source revision is independently useful, whereas X484's demonstration-only agreement was not. Here the contract is authored, not inferred; correctness is relative to it.

[Protocol](../../docs/wsp-conditional-bank-protocol.md). Twelve histories, two source revisions, 24 contracts, 960 row-contract pairs per precision. Authoritative mock source explicitly supplies field types, predicates, logic and output atoms. 864 valid and 96 invalid per precision; no real external authority, no training, no pretrained transformer, and no natural-language understanding claim. The fixed core encodes ASCII raw, upper and lower codepoints. A shared 128-step recurrence tracks selected last code and presence for two predicates; typed numeric comparisons, signed Boolean gates and fixed lane mux compute branch and output without a host-selected branch. Host validates/encodes the raw types and decodes emitted symbol lanes.

| Measurement | FP32 | FP16 |
|---|---:|---:|
| Valid outputs exact | 864/864 | 864/864 |
| Invalid holds | 96/96 | 96/96 |
| Independently checked panels | 122,880 | 122,880 |
| Current/source/revision/CAS gate checks | 156/156 | 156/156 |
| Modified bank/core gate rejections | 120/120 | 120/120 |
| Unchecked modifications change trace or output | 120/120 | 120/120 |
| Shared case table bytes | 1,548 | 774 |
| Per-contract bank bytes | 3,332 | 1,666 |
| Encode CPU sec | .01862 | .00945 |
| Compile/fingerprint CPU sec | .01877 | timer returned 0 |
| Forward/decode/trace CPU sec | .49514 | .60222 |
| Registry lifecycle CPU sec | .03005 | .06680 |
| Exact interpreter CPU sec | .00454 | .00393 |

The primary forward-only ratio to ordinary exact is about 109x/153x slower; full cost is worse. Repeat FP32 forward .39109s, exact .01190s; FP16 .65594s vs .00400s. FP16 compile primary clock returned zero, repeat .01680s; do not treat zero as free. The numerical forward includes full trace construction and decoding. These measurements are not a production optimized kernel comparison; no economic case for replacing ordinary code on this workload. Count all development verification and mutations too: overall primary 8.712 CPU s, repeat 8.176, independent audit 3.551; peak RSS 31,044/31,040/25,344 KiB. No energy measurement.

Actual SQLite CAS and reopen for each contract. Local gate checks current registry token, canonical contract, trusted current-source digest and fingerprint of coefficient bank plus shared core. All tested stale-source-before-promotion, stale token, altered contract, bad source/token, old-bank/new-token, and stale CAS comparisons have expected outcomes. Mutations alter one coefficient in each of predicate field, target, logic, output case, or shared core; all denied by fingerprint and all change the unchecked numerical trace or terminal. This is a mock release-eligibility comparison, not an atomic production dispatch gate, digital signature/security proof, or guarantee of semantic completeness. Caller must obtain an independently trusted current revision. Authorization gate was exercised separately from numerical forward and no external output release occurred.

Independent audit reconstructs coefficient bytes from separate scalar layout, full prefix-state tensors from ordinary string prefixes, truth bits, branch, outputs and source/token hashes. 245,760 row-panel states including invalid/padding diagnostics (each has two predicate lanes with last code and seen bit); 1,920 row outputs; 312 gate receipts; 192 deliberate receipt corruptions rejected. Unchecked mutation change flags are primary diagnostics; audit checks the denial booleans and expected mutation categories, not an independent mutated forward. Exact repeat receipt digest `725a0e6f88d3d43be8eb2981805af1ae95157d55083851bf93e81ecc892fc350`. Shared generator, no generalization to real user policies.

## Gates

All six pass: split, exact outputs/holds, independent panel/branch fidelity, revision and fingerprint checks, repeat/independent receipt mutation rejections, CPU bound and accounting. Functional only.

## Reproduce

Freeze: e24089d5a54feb7ae45d50bc87033555c61ffaff.

```bash
export PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
(ulimit -t 240; python3 tools/x485_conditional_bank.py /tmp/x485-primary.json > /tmp/x485-primary-score.json)
(ulimit -t 240; python3 tools/x485_conditional_bank.py /tmp/x485-repeat.json > /tmp/x485-repeat-score.json)
(ulimit -t 240; python3 tools/audit_x485_conditional_bank.py /tmp/x485-primary.json > /tmp/x485-audit-score.json)
cmp /tmp/x485-primary.json /tmp/x485-repeat.json
python3 -m unittest discover -s tests -p 'test_wsp*.py'
```

51 WSP regression tests passed. The authored program compiler rejects unsupported predicate, output, field and target types. No real user data, no model call, no paid resources.

## Next

Keep the exact interpreter as deployment baseline. The remaining question is acquisition of a *correct source contract*, not wider recurrence. Use an actual pinned Dory or Inkling constrained proposal from natural-language source rules and conflicting revision evidence; compare 1 vs adaptive depth with exact content-level acceptance, ordinary lexical/typed baseline, unknown semantics and ambiguous clauses held rather than compiled. Do not infer semantic authorization from the tensor replay. For W1/W2 pass the source span/revision, proposed typed rule, independent acceptance and current artifact identity to the durable worker; test changes during validation/dispatch before claiming atomic execution.
