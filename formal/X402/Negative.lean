import Recovery
-- This false theorem would treat write authority alone as replay permission.
theorem invalid_replay : recover .unknown true false = .retry := by decide
