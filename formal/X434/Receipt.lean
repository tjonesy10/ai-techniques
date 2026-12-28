structure Binding where
  provider : Nat
  scope : Nat
  key : Nat
  payload : Nat
  deriving DecidableEq, Repr
structure Receipt where
  binding : Binding
  effect : Nat
  deriving DecidableEq, Repr
structure Grant where
  scope : Nat
  key : Nat
  actor : Nat
  revision : Nat
  allowed : Bool
  deriving Repr
inductive Decision where
  | holdRead | invalidEvidence | conflict | first | replay
  deriving DecidableEq, Repr

def readAllowed (expected : Binding) (actor rev : Nat) (grant : Grant) : Bool :=
  grant.allowed && decide (rev ≠ 0) && decide (grant.revision = rev) &&
    decide (grant.actor = actor) && decide (grant.scope = expected.scope) &&
    decide (grant.key = expected.key)
def evidenceValid (expected : Binding) (observed : Receipt) (authenticated : Bool) : Bool :=
  authenticated && decide (observed.binding = expected) && decide (observed.effect ≠ 0)
def release (expected : Binding) (actor rev : Nat) (grant : Grant)
    (observed : Receipt) (authenticated : Bool) (prior : Option Receipt) : Decision :=
  if readAllowed expected actor rev grant then
    if evidenceValid expected observed authenticated then
      match prior with
      | none => .first
      | some p => if p = observed then .replay else .conflict
    else .invalidEvidence
  else .holdRead
def admitted : Decision → Bool
  | .first | .replay => true
  | _ => false

theorem read_current_iff (d : Binding) (a r : Nat) (g : Grant) :
    readAllowed d a r g = true ↔ g.allowed = true ∧ r ≠ 0 ∧
      g.revision = r ∧ g.actor = a ∧ g.scope = d.scope ∧ g.key = d.key := by
  simp [readAllowed, Bool.and_eq_true, and_assoc]

theorem evidence_exact_iff (d : Binding) (o : Receipt) (auth : Bool) :
    evidenceValid d o auth = true ↔ auth = true ∧ o.binding = d ∧ o.effect ≠ 0 := by
  simp [evidenceValid, Bool.and_eq_true, and_assoc]

theorem first_iff (d : Binding) (a r : Nat) (g : Grant) (o : Receipt)
    (auth : Bool) (p : Option Receipt) :
    release d a r g o auth p = .first ↔
      readAllowed d a r g = true ∧ evidenceValid d o auth = true ∧ p = none := by
  cases hr : readAllowed d a r g <;> cases he : evidenceValid d o auth <;>
    cases p <;> simp [release, hr, he]
  split <;> simp_all

theorem replay_iff (d : Binding) (a r : Nat) (g : Grant) (o : Receipt)
    (auth : Bool) (p : Option Receipt) :
    release d a r g o auth p = .replay ↔
      readAllowed d a r g = true ∧ evidenceValid d o auth = true ∧ p = some o := by
  cases hr : readAllowed d a r g <;> cases he : evidenceValid d o auth <;>
    cases p <;> simp [release, hr, he]

theorem denied_no_release (d : Binding) (a r : Nat) (g : Grant) (o : Receipt)
    (auth : Bool) (p : Option Receipt) (h : readAllowed d a r g = false) :
    release d a r g o auth p = .holdRead := by simp [release,h]

theorem conflicting_history_holds (d : Binding) (a r : Nat) (g : Grant) (o p : Receipt)
    (auth : Bool) (hr : readAllowed d a r g = true) (he : evidenceValid d o auth = true)
    (h : p ≠ o) : release d a r g o auth (some p) = .conflict := by
  simp [release,hr,he,h]

#print axioms read_current_iff
#print axioms evidence_exact_iff
#print axioms first_iff
#print axioms replay_iff
#print axioms denied_no_release
#print axioms conflicting_history_holds
