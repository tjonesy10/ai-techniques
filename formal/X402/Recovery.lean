inductive Evidence where
  | receipt | closedAbsent | unknown
  deriving DecidableEq, Repr
inductive Original where
  | committed | pending | absent
  deriving DecidableEq, Repr
inductive Decision where
  | settle | retry | deny | hold
  deriving DecidableEq, Repr

def recover (e : Evidence) (write stableLive : Bool) : Decision :=
  match e with
  | .receipt => .settle
  | .closedAbsent => if write then .retry else .deny
  | .unknown => if write && stableLive then .retry else .hold

-- Evidence is assumed truthful and scoped to this exact predecessor.
def sound (e : Evidence) (o : Original) : Prop :=
  match e with
  | .receipt => o = .committed
  | .closedAbsent => o = .absent
  | .unknown => True

-- Provider contract: a live same-key replay coalesces pending or committed
-- predecessors. Pending original commits by final observation.
def effectCount (d : Decision) (o : Original) (stableLive : Bool) : Nat :=
  if d = .retry then
    if o = .absent ∨ stableLive = true then 1 else 2
  else if o = .absent then 0 else 1

def immediatelyComplete (d : Decision) (o : Original) : Bool :=
  if d = .settle then true
  else if d = .retry then o != .pending else false

def eligible (e : Evidence) (o : Original) (write stableLive : Bool) : Bool :=
  e == .receipt || (write && (e == .closedAbsent || (stableLive && o != .pending)))

theorem retry_positive (e : Evidence) (w l : Bool)
    (h : recover e w l = .retry) :
    w = true ∧ (e = .closedAbsent ∨ l = true) := by
  cases e <;> cases w <;> cases l <;> simp_all [recover]

theorem settle_requires_receipt (e : Evidence) (w l : Bool)
    (h : recover e w l = .settle) : e = .receipt := by
  cases e <;> cases w <;> cases l <;> simp_all [recover]

theorem deny_requires_closed (e : Evidence) (w l : Bool)
    (h : recover e w l = .deny) : e = .closedAbsent ∧ w = false := by
  cases e <;> cases w <;> cases l <;> simp_all [recover]

theorem unresolved_hold (w l : Bool)
    (h : w = false ∨ l = false) : recover .unknown w l = .hold := by
  cases w <;> cases l <;> simp_all [recover]

theorem no_duplicate (e : Evidence) (o : Original) (w l : Bool)
    (h : sound e o) : effectCount (recover e w l) o l ≤ 1 := by
  cases e <;> cases o <;> cases w <;> cases l <;> simp_all [sound, recover, effectCount]

theorem completion_equivalence (e : Evidence) (o : Original) (w l : Bool)
    (h : sound e o) : immediatelyComplete (recover e w l) o = eligible e o w l := by
  cases e <;> cases o <;> cases w <;> cases l <;> simp_all [sound, recover, immediatelyComplete, eligible, bne, BEq.beq]

#print axioms retry_positive
#print axioms settle_requires_receipt
#print axioms deny_requires_closed
#print axioms unresolved_hold
#print axioms no_duplicate
#print axioms completion_equivalence
