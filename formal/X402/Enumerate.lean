import Recovery
def evidenceText : Evidence → String
  | .receipt => "receipt"
  | .closedAbsent => "closed_absent"
  | .unknown => "unknown"
def decisionText : Decision → String
  | .settle => "settle"
  | .retry => "retry_same"
  | .deny => "deny"
  | .hold => "hold"
def main : IO Unit := do
  for e in [Evidence.receipt, .closedAbsent, .unknown] do
    for w in [false, true] do
      for l in [false, true] do
        IO.println s!"{evidenceText e}|{w}|{l}|{decisionText (recover e w l)}"
