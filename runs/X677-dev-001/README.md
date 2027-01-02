# X677: blind qualification bridge audit

**Structural gate PASS; semantic validity not independently established.**
The frozen [protocol](../../docs/qasc-bridge-audit.md) and implementation
were published in commit 40afc28a00ba87d9b821b3fce51fd2e11d0bd1f1
before displaying the twelve fresh questions and both facts.

All twelve rows are retained. Same-author source review proposed five
two-fact bindings, withheld five for insufficient support (scope mismatch,
measurement versus scale, absent suitable answer, sound source distinction,
and unstated habitat inference) and withheld two because a single fact
already sufficed. No labels, combinedfact, reserve question displays or
model forwards. Source review distinguishes support from matching the
publisher's intended choice. In particular, a plausible everyday inference
may require an unstated premise. No raw source text or annotations
containing source phrases are committed.

Five proposals carry canonical answer indices and two exact source-bound
spans; held rows carry neither. All six structural mutations rejected:
wrong row, altered content hash, out-of-range span, changed span digest,
out-of-range choice and answer carried on a hold. Two exact check replays
matched, and four synthetic tests passed. The checks validate identity,
not the meaning of the spans. Reviewer judgment must not become an
automatic release policy or independent ground truth.

Replay:

```sh
python -m tools.x677_qasc_bridge check ../qasc ../sciq runs/X676-dev-001/manifest.json runs/X677-dev-001/decisions.json
python -m unittest tests.test_x677_qasc_bridge
```

Two checks consumed 7.461195 CPU seconds, 5.81627 wall seconds, 159624 KiB
peak child RSS. This excludes the original source display/bind and
unmeasured author review, so it is not a cost comparison with Dory.
No operational release or model-quality score. Next separately preregister
publisher-label comparison and independent semantic review of the frozen
proposals, including held rows. Keep the 13 reserve cases unopened.
