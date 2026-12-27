import Provider
open Provider

def bi (b : Bool) : Nat := if b then 1 else 0
def effectText (e : Effect) : String := s!"{e.actor},{bi e.grant},{e.epoch}"
def showEffects (es : List Effect) : String := String.intercalate ";" (es.map effectText)

def main : IO Unit := do
  for kind in ["historical", "pending", "absent"] do
    for g in [false, true] do
      for v in [false, true] do
        for order in ["PRV", "PVR", "RPV", "RVP", "VPR", "VRP"] do
          let mut s : State := ⟨g, 0, kind == "pending", if kind == "historical" then [⟨"H", true, 0⟩] else []⟩
          for c in order.toList do
            let op := if c == 'P' then Op.predecessor else if c == 'R' then Op.recovery else Op.assign v
            let (result, next) := step s op
            s := next
            IO.println s!"{kind}|{bi g}|{bi v}|{order}|{c}|{result}|{bi s.grant}|{s.generation}|{showEffects s.effects}"
