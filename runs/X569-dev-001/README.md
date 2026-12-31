# X569: source admission stopped

Both independently pinned Git objects were retrieved, their full byte
length and Git blob hashes matched, but **both files have duplicate
`op` member names**. Strict JSON object decoding rejects them as
specified in the [frozen protocol](../../docs/pointer-recurrent-patch-protocol.md).
No case labels, numeric transitions, or operation outcomes scored.

| File | SHA256 | Admission |
|---|---|---|
| tests.json | de3dce3d0d5029fed83007e50b54607750dd3d1478d3c59ca35fdc18fb1a04ae | Duplicate op |
| spec_tests.json | a26b050292207033e5cccc5d6102b7bd6f8add7db0d0680e5d46a7ecf40a8c7b | Duplicate op |

The source is not unusable, but quietly choosing the first or last
member is unacceptable. X570 will independently quarantine each
entire top-level row that contains duplicate members, then score all
other eligible rows on this already acquired source as a development
exercise, not a pristine source holdout. No claim of successful X569.
