structure Ledger where
  cap : Nat
  total : Nat
  receipts : List (Nat × Nat)
  deriving DecidableEq, Repr

def chargeSum : List (Nat × Nat) → Nat
  | [] => 0
  | (_, a) :: tail => a + chargeSum tail

def lookupCharge (id : Nat) : List (Nat × Nat) → Option Nat
  | [] => none
  | (i, a) :: tail => if i = id then some a else lookupCharge id tail

def consistent (s : Ledger) : Prop :=
  s.total = chargeSum s.receipts ∧ s.total ≤ s.cap

def charge (s : Ledger) (id amount : Nat) : Option Ledger :=
  match lookupCharge id s.receipts with
  | some previous => if previous = amount then some s else none
  | none =>
      if s.total + amount ≤ s.cap then
        some { s with total := s.total + amount, receipts := (id, amount) :: s.receipts }
      else none

theorem retry_idempotent (s : Ledger) (id amount : Nat)
    (h : lookupCharge id s.receipts = some amount) :
    charge s id amount = some s := by
  simp [charge, h]

theorem conflicting_retry_rejected (s : Ledger) (id amount previous : Nat)
    (h : lookupCharge id s.receipts = some previous) (different : previous ≠ amount) :
    charge s id amount = none := by
  simp [charge, h, different]

theorem fresh_over_cap_rejected (s : Ledger) (id amount : Nat)
    (h : lookupCharge id s.receipts = none) (over : ¬ s.total + amount ≤ s.cap) :
    charge s id amount = none := by
  simp [charge, h, over]

theorem fresh_exact (s : Ledger) (id amount : Nat)
    (h : lookupCharge id s.receipts = none) (within : s.total + amount ≤ s.cap) :
    charge s id amount =
      some { s with total := s.total + amount, receipts := (id, amount) :: s.receipts } := by
  simp [charge, h, within]

theorem consistent_preserved (s out : Ledger) (id amount : Nat)
    (valid : consistent s) (accepted : charge s id amount = some out) :
    consistent out := by
  unfold charge at accepted
  split at accepted
  · split at accepted
    · injection accepted with same
      subst out
      exact valid
    · simp at accepted
  · split at accepted
    · rename_i within
      injection accepted with same
      subst out
      exact ⟨by simp [chargeSum, valid.1, Nat.add_comm], within⟩
    · simp at accepted

#print axioms retry_idempotent
#print axioms conflicting_retry_rejected
#print axioms fresh_over_cap_rejected
#print axioms fresh_exact
#print axioms consistent_preserved
