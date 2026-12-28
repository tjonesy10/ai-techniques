# X444: Typed memory authority and taint gate

[Protocol](../../docs/persistent-worker-formal-memory-gate.md) · [metrics](metrics.json) · [proof receipts](proof.txt)

**All six preregistered gates pass on the synthetic domain.** Lean proves ten abstract statements (ordinary Lean axioms propext, Classical.choice, Quot.sound; no sorryAx). Rust and independent Python agree with executable Lean for all 6,588 ordered valuations, including 3,078 grant cases, 3,510 taint admission cases and only one allowed grant. Exact output SHA-256: `2f69229f4c19dfcf2122886d1ababb7bd6e1c03e54bbf9410aec4e3267ad2c3b`. This finite correspondence is not an unbounded Rust-to-Lean refinement proof.

Nineteen separately compiled source mutants (16 singles, three doubles) all differ from the independent oracle: e.g. removing exact authentication produces one forbidden grant, omitting either parent external or agent propagation produces 500 incorrect valuations, and unmarking derived summaries produces 81. Eight malformed CLI inputs fail before emitting any decision. All four independent output corruption/fixture controls are detected.

Four actual local W0 histories and four fresh repeats, Rust receipt + analytics + memory gate under SQLite locks:
- Per four-history run: 36 release attempts: 4 first settlements, 8 authorized replays, 20 invalid-semantics holds and 4 read-permission holds. The previous source-version report is held even with an identical numeric value. Exactly one settled row per case. Signed wrong-kind and forged-signature rows are directly inserted into synthetic immutable grant storage as negative controls. Positive outcome credit does not authorize.
- All eight correct numeric reports, four taint traces and immutable grant counts match the fixed oracle; fresh repeat of the four histories exactly matches.
- Actual adapter resolves HMAC, references, read authority and current numeric report semantics; Rust additionally agrees with existing Python grant selection. Both locks remain held through local commit. This does **not** prove real authentication, source truth, race freedom, arbitrary secret recognition or external delivery semantics. Rust's taint implementation was exercised on finite cases, while the actual W0 taints are computed by X441's existing Python admission implementation.

## Reproduction

Toolchains pinned to Rust 1.101.0 and Lean 4.37.1. From the repo, set R and L to the respective executable paths; B to a writable build directory. Verify official archive hashes before extraction (Rust compiler `e4b015cbd2cc8abd44ab79e97f813e9f6053069ef1cb3093829d2f25e1a6baed`, std `6114df92459b012144a6cdefd7779549344a115cb145d55541a51cba7719b3b4`, Lean release `dd354d8f12414de3ca9c53290c70c38f4272bd6d6c9b659da24fd3438873bea1`).

```sh
"$R" --edition=2024 -O --crate-name verified_ir --crate-type rlib runtime/verified/src/lib.rs -o "$B/libverified_ir.rlib"
for k in memory_gate receipt_gate analytics_gate; do
  "$R" --edition=2024 -O runtime/verified/src/bin/$k.rs --extern verified_ir="$B/libverified_ir.rlib" -o "$B/$k"
done
LEAN_PATH="$B" "$L" -o "$B/Memory.olean" formal/X444/Memory.lean > "$B/proof.txt"
LEAN_PATH="$B" "$L" --run formal/X444/Enumerate.lean > "$B/lean.tsv"
python3 -m tools.x444_memory_gate --memory-gate "$B/memory_gate" --receipt-gate "$B/receipt_gate" --analytics "$B/analytics_gate" --rust "$R" --lean "$B/lean.tsv" --proof "$B/proof.txt" --out "$B/metrics.json"
```

Final audit 6.866s wall, 0.431s parent CPU and 6.765s child CPU, child max RSS 120,684 KiB, inclusive of mutant compilation and both integrated repetitions, but excluding acquisition and initial Lean and Rust build. Two earlier aborted attempts incurred additional CPU/labor and did not persist scored output: [attempt 1](attempt1-failure.txt) and [attempt 2](attempt2-failure.txt). Both were corrected without changing oracle, implementation, protocol or thresholds; originally frozen protocol remains in the receipt. These numbers are not inference efficiency evidence. No watt measurement or paid compute.

Recommendation: implement a single-process typed boundary or compare direct library invocation only after a preflight of whether the duplicate process/check overhead matters. The next coverage gap is end-to-end model competence on a fresh narrow task and exact data provenance; do not increase reasoning scaffolding before that.
