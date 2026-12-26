# X207 planned: fixed risk-ranked higher-precision fallback

[Registered protocol](../../docs/precision-cascade-protocol.md). Pinned historical QUINT8 global and first FP32 global receipt digests; synthetic risk/policy audit passes. Dependent on X205 independently verified full-census FP32 transparency. No cascade outcomes yet. After X205 completes, freeze verified audit digest in source manifest before scoring. If transparency fails, do not score. Run from repository root with pinned X197 environment.

```sh
for rep in first repeat; do
  python -m tools.x207_run /tmp/x198-local /tmp/x205-local "/tmp/x207-local/$rep" || exit 1
done
python -m tools.x207_audit /tmp/scifact /tmp/x197-model /tmp/x196-local/first /tmp/x198-local /tmp/x205-local /tmp/x207-local/first /tmp/x207-local/repeat /tmp/x207-local/audit.json
```

This evaluates alternative allocations from actual prior vectors, not new neural inference or measured deployment cost.
