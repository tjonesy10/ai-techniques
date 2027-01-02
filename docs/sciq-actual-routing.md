# X666: actual selective Dory inference process

Retrospective routing in [X664](../runs/X664-dev-001/README.md) estimated
a 40.7% one-loop forward CPU reduction. Test whether that reduction survives
real execution. Reuse exactly the 12 already scored development questions;
this is a timing reproduction, not independent accuracy or transfer.
Use identical pinned SciQ source and Dory Q4_K_M checkpoint/runtime, six
threads, one loop, 1024 context and same choice probe. Clone the X655 probe
with only a command-line explicit expected batch count (12 or 24); no change
to logits, decoding or context. Preserve the X664 manifest and input hash.

Two fresh-process pairs in order direct, routed, routed, direct (ABBA).
Each arm re-reads source, reconstructs the full fixed manifest and prompts,
verifies them against X664, then sends 24 views to the direct probe or only
the 12 non-unique-literal views to the routed probe. Routing recomputes
unique literal matches, skips the other six pairs entirely and merges the
literal and counterbalanced model selections. No label-based routing or
retries. Model process always includes fresh load; retained files/cache are
shared. Verify exact local files and runtime once as shared setup; capture
setup separately (including source download/build, dependency and hash time
where measurable). Each process measures parent + child CPU/wall through
source preparation, inference and result reduction; child model peak RSS is
reported separately, not full-system peak. Label-based evaluation follows
the frozen raw predictions and is separately timed. Compare actual choices
to original same-depth raw outputs, confirm exactly 24/12/12/24 forwards,
report correct/wrong/hold, parent and child CPU/wall, CPU per correct and
ratio per pair, shared setup and cold amortization accounting. No claim of
actual online-serving latency or generalization.

Qualification: both pairs have identical choices across all 12 rows,
>=10 correct releases, zero incorrect; route uses half the model forwards;
both pairs >=25% reduction in full request-process CPU and lower wall time
than corresponding direct arm. No selection across repeats. Independently
reconstruct subset, source labels, logits and release choices, check
receipt digests, all 72 real forwards, exact correspondence between repeat
and original decisions. If any failure, retain and stop; no re-run or tuning.
Focused regression cases include missing/duplicate route input, wrong
manifest, exact batch count, mismatched prediction/merge. Only local CPU;
setup 1200 wall seconds, per process 300 wall/1800 CPU seconds.
