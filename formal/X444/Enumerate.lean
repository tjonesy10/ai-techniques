import Memory
def fromBits (n : Nat) : Taint := ⟨n.testBit 0,n.testBit 1,n.testBit 2⟩
def bits (t : Taint) : Nat := (if t.external then 1 else 0)+(if t.agent then 2 else 0)+(if t.derived then 4 else 0)
def label (k : Kind) (p : List Taint) : String :=
  match admission k p with
  | none => "discard"
  | some v => s!"{bits v}:{if factual k v then 1 else 0}"
def kinds : List Kind := [.external,.agent,.ownerFact,.proposal,.summary,.credential]
def main : IO Unit := do
  for k in kinds do
    for m in List.range 512 do
      let c : Binding := ⟨1,if m.testBit 0 then 0 else 1,1,1,1⟩
      let v := fun i => if m.testBit i then 2 else 1
      let g : Binding := ⟨v 1,v 2,v 3,v 4,v 5⟩
      IO.println (if eligible k c g (!m.testBit 6) (!m.testBit 7) (!m.testBit 8) then "allow" else "hold")
    IO.println (label k [])
    for i in List.range 8 do
      IO.println (label k [fromBits i])
      for j in List.range 8 do
        IO.println (label k [fromBits i,fromBits j])
        for h in List.range 8 do
          IO.println (label k [fromBits i,fromBits j,fromBits h])
  for k in kinds do
    let c : Binding := ⟨1,0,1,1,1⟩
    IO.println (if eligible k c c true true true then "allow" else "hold")
