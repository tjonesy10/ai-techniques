import Fence
example : publish { epoch := 2, owner := some 2, effect := none, receipt := none }
  1 1 1 = some { epoch := 2, owner := some 2, effect := some 1, receipt := some 1 } := by
  decide
