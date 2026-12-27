import Std

namespace Provider
structure Effect where
  actor : String
  grant : Bool
  epoch : Nat
  deriving Repr, DecidableEq

structure State where
  grant : Bool
  generation : Nat
  pending : Bool
  effects : List Effect
  deriving Repr, DecidableEq

inductive Op where
  | predecessor | recovery | assign (grant : Bool)
  deriving Repr, DecidableEq

def step (s : State) (op : Op) : String × State :=
  match op with
  | .assign g => ("assigned", {s with grant := g})
  | .predecessor =>
    if !s.pending then ("none", s)
    else if s.grant && s.generation == 0 && s.effects.isEmpty then
      ("committed", {s with effects := [⟨"P", s.grant, 0⟩]})
    else ("blocked", s)
  | .recovery =>
    if !s.effects.isEmpty then ("settled", s)
    else if !s.grant then ("denied", s)
    else ("committed", {s with generation := s.generation+1,
                       effects := [⟨"R", s.grant, s.generation+1⟩]})

def valid (s : State) : Prop :=
  s.effects.length ≤ 1 ∧ ∀ e ∈ s.effects, e.grant = true

theorem preserves (s : State) (op : Op) (h : valid s) :
    valid (step s op).2 := by
  cases op with
  | assign g => exact h
  | predecessor =>
    simp only [step]
    split
    · exact h
    · split
      · rename_i hc
        simp_all [valid, Bool.and_eq_true]
      · exact h
  | recovery =>
    simp only [step]
    split
    · exact h
    · split
      · exact h
      · rename_i hc
        simp_all [valid]

def run (s : State) : List Op → State
  | [] => s
  | op :: rest => run (step s op).2 rest

theorem run_valid (s : State) (ops : List Op) (h : valid s) :
    valid (run s ops) := by
  induction ops generalizing s with
  | nil => exact h
  | cons op rest ih => exact ih _ (preserves s op h)

theorem receipt_settles (s : State) (h : s.effects ≠ []) :
    step s .recovery = ("settled", s) := by
  cases s with
  | mk g n p es =>
    cases es <;> simp_all [step]

theorem denied_unchanged (s : State) (h : s.effects = []) (g : s.grant = false) :
    step s .recovery = ("denied", s) := by
  simp [step, h, g]

theorem fenced_predecessor (s : State) (h : s.generation ≠ 0) :
    (step s .predecessor).2 = s := by
  simp [step]
  split
  · rfl
  · simp [h]

theorem assignment_preserves (s : State) (g : Bool) :
    (step s (.assign g)).2.effects = s.effects := rfl

theorem commit_requires_grant (s : State) (op : Op)
    (h : (step s op).1 = "committed") : s.grant = true := by
  cases op <;> simp only [step] at h
  · split at h
    · contradiction
    · split at h
      · rename_i hc
        simp_all [Bool.and_eq_true]
      · contradiction
  · split at h
    · contradiction
    · split at h
      · contradiction
      · simp_all
  · contradiction

theorem denies_not_closed :
    let s : State := ⟨false, 0, true, []⟩
    (step s .recovery).1 = "denied" ∧
    (step (step (step s .recovery).2 (.assign true)).2 .predecessor).1 = "committed" := by decide

#print axioms preserves
#print axioms run_valid
#print axioms receipt_settles
#print axioms denied_unchanged
#print axioms fenced_predecessor
#print axioms assignment_preserves
#print axioms commit_requires_grant
#print axioms denies_not_closed
end Provider
