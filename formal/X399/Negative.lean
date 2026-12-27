import Ledger

-- Intentionally false: a new charge cannot replace the total.
example : charge ⟨10, 3, [(0, 3)]⟩ 1 2 = some ⟨10, 2, [(1, 2), (0, 3)]⟩ := by
  decide
