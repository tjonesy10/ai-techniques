# X551: conditional cross-service reference acquisition

Protocol: [frozen copy handoff](../../docs/cross-service-copy-protocol.md),
published before test download as `c66d74408dc4f8378b0a18808a6b606ccde722b5`.
Source: MultiWOZ 2.2 publisher revision
[`fe0c8e65`](https://github.com/budzianowski/multiwoz/tree/fe0c8e65cfcd8462bd33c86e35f21addc84ca82b/data/MultiWOZ_2.2).
Only public JSON data consumed, no upstream code run. Prior states and target
slot supplied by annotations; source identity and literal/copy distinction
hidden from the proposer. No model, actual clarification or booking action.

## Result

| Measure | Recency | Directional cue |
|---|---:|---:|
| Exact source and prior value, first | 127/199 (63.82%) | 162/199 (81.41%) |
| Exact source and prior value, top two | 198/199 (99.50%) | 198/199 (99.50%) |
| Full compatible catalog | 199/199 | 199/199 |
| Mean displayed source slots (plus other) | 0.942 | 0.942 |
| Mean full source slots (plus other) | 0.978 | 0.978 |
| Literal spans with misleading nonempty copy menu | 141/338 | 141/338 |
| Copy cases with equal-value wrong-source option | 10 | 10 |
| Autonomously authorized | 0 | 0 |

The 1,000 publisher test dialogues contain two exact utterance-sequence
overlaps with development (`PMUL1978.json`, `PMUL3596.json`) and one
intra-test duplicate sequence (`PMUL1982.json`). All three excluded by
frozen rule; **split gate fails** rather than pretending pristine design.
Remaining 997 dialogues contain 537 eligible annotations, 199 copy and
338 literal. All literal offsets and current copy values agree with source.
Independent reverse-scan reconstruction agrees exactly on 1,074 receipts
(two arms), including candidate slot, current revision, exact values by
digest, same-value collisions, menu and source label. Forward/reverse
receipt digests identical within each arm; audit errors zero. No missing
source or conflicting prior value in this restricted cohort. This is the
dataset's conditional source qualification, not automatic user-intent
inference; all source and target labels are publisher annotations.
No external human review was performed; the independent algorithm is local.

Five of six integrity gates, four of five adoption conditions; **no
adoption** because split gate and incremental top-two gain failed. The
directional heuristic improves top-one accuracy but cannot justify auto
selection. This dataset's complete prior state makes options unusually
small; most service frames are repeated each turn, so the recency baseline
has frequent ties resolved by lexical slot name. A two-choice menu already
covers nearly all annotations, and saving just 0.036 choices over full is
not practically meaningful. 37/199 first-choice copy errors remain even
with cues. On 141 literal cases, any forced copy is wrong. A future worker
should present full small compatible typed menus plus other, clarify the
actual bound source, and use the confirmed dependency identity to re-open
work when the source value changes. Need genuine recorded clarification
or independent state extraction under natural revisions to claim autonomy.
This result supplies a narrow cross-obligation candidate interface, not
a new general reasoner.

## Reproduction and accounting

Download the JSON files from the pinned commit:

```sh
base=https://raw.githubusercontent.com/budzianowski/multiwoz/fe0c8e65cfcd8462bd33c86e35f21addc84ca82b/data/MultiWOZ_2.2
mkdir -p /tmp/x551-data/test
curl -fsSL "$base/dev/dialogues_001.json" -o /tmp/x551-data/dialogues_001.json
for f in dialogues_001.json dialogues_002.json; do
  curl -fsSL "$base/test/$f" -o "/tmp/x551-data/test/$f"
done
python3 -m tools.x551_cross_service /tmp/x551-data/dialogues_001.json /tmp/x551-data/test/dialogues_001.json /tmp/x551-data/test/dialogues_002.json runs/X551-heldout-001
python3 -m tools.audit_x551 /tmp/x551-data/dialogues_001.json /tmp/x551-data/test/dialogues_001.json /tmp/x551-data/test/dialogues_002.json runs/X551-heldout-001
python3 -m unittest discover -s tests -p test_x551_cross_service.py -v
```

Both test blob IDs verified before scoring; SHA256 and file sizes in
[result](result.json). All receipt rows in [recency](recency.jsonl)
and [cue](cue.jsonl); hashed values, utterances and state, no raw dialogue
content. [Audit](audit.json) checked every receipt and no extras.
Times (CPU seconds, selection/rank and canonical serialization digest):
recency forward 0.398809/reversed 0.056934; cue forward 0.065290/reversed
0.062567. First run includes initialization/GC effects; no latency/speed
claim. JSON parsing and file writes outside arm timers, included in full
combined invocation with audit: ~2.3 wall seconds, acquisition and
dependency setup separately excluded. No peak memory or energy claimed.
