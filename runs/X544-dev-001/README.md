# X544: blocked independent-coordinate replay

Frozen at `2a75bffd9f676962ba5ad547feb7a12385ba9ae8`.
The exact pinned dev source, SHA256
`8da095a819af6db3c14877c6df2d4d29960e41d1a63dd1fa853507bd2a616af5`,
contains 278 documents and 1,668 questions, but **zero** questions contain
the `mappings` field required by the protocol. The first execution stopped
with `KeyError: 'mappings'` during source qualification before any
receipt replay or timing measurement. The train file likewise has no
mapping fields (0/13,215 questions), and the pinned directory contains
only dev, train, test and test_gold. No upstream code was run.

Do not derive supposedly independent coordinates from gold numerical answers,
or silently replace the frozen dev source. X544 therefore has no scored
outcome and all gates are unevaluated. The next bounded experiment can
use the existing test_gold source retrospectively for an integration check,
explicitly not claiming a new cohort. A truly new coordinate-labeled source
remains necessary for independent transfer.

The conservative span boundary regression passed on a synthetic amount and
legal citation. This does not establish semantic qualification on dev.
