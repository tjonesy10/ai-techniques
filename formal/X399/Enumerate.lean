import Ledger

def dumpReceipts (s : Ledger) : String :=
  String.intercalate "," (s.receipts.map fun (i, a) => s!"{i}:{a}")

def emitTrace (cap : Nat) (events : List (Nat × Nat)) : IO Unit := do
  let mut s : Ledger := ⟨cap, 0, []⟩
  let mut step := 0
  let key := String.intercalate "," (events.map fun (i, a) => s!"{i}:{a}")
  for (id, amount) in events do
    let next := charge s id amount
    let ok := next.isSome
    if let some new := next then s := new
    IO.println s!"{cap}|{key}|{step}|{ok}|{s.total}|{dumpReceipts s}"
    step := step + 1

def main : IO Unit := do
  let options := (List.range 2).flatMap fun i => (List.range 3).map fun a => (i, a+1)
  for cap in List.range 7 do
    for a in options do
      for b in options do
        for c in options do
          emitTrace cap [a,b,c]
