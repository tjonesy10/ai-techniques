import Receipt
def val (mask i : Nat) : Nat := if mask.testBit i then 2 else 1
def name : Decision → String
  | .holdRead => "hold_read"
  | .invalidEvidence => "invalid_evidence"
  | .conflict => "conflict"
  | .first => "first"
  | .replay => "replay"
def main : IO Unit := do
  let expected : Binding := ⟨1,1,1,1⟩
  for mask in List.range 4096 do
    let grant : Grant := ⟨val mask 1, val mask 2, val mask 3, val mask 4, !mask.testBit 0⟩
    let obs : Receipt := ⟨⟨val mask 6,val mask 7,val mask 8,val mask 9⟩,
      if mask.testBit 10 then 0 else 1⟩
    let rev := if mask.testBit 11 then 0 else 1
    for m in List.range 4 do
      let prior := if m = 0 then none else if m = 1 then some obs
        else if m = 2 then some {obs with effect := obs.effect + 1}
        else some {obs with binding := {obs.binding with payload := obs.binding.payload + 1}}
      IO.println s!"{mask}\t{m}\t{name (release expected 1 rev grant obs (!mask.testBit 5) prior)}"
