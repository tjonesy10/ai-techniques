inductive Scope where
  | north | south
  deriving DecidableEq, Repr
inductive Metric where
  | units | amount | count
  deriving DecidableEq, Repr
structure Spec where
  scope : Option Scope
  metric : Metric
  deriving DecidableEq, Repr
inductive Reason where
  | conflict | missingScope | missingSource
  deriving DecidableEq, Repr
inductive Decision where
  | act (scope : Scope) (metric : Metric) (source : Nat)
  | hold (reason : Reason)
  deriving DecidableEq, Repr

def classify : List Spec → Option Nat → Decision
  | [⟨none, _⟩], _ => .hold .missingScope
  | [⟨some s, m⟩], some r => .act s m r
  | [⟨some _, _⟩], none => .hold .missingSource
  | _, _ => .hold .conflict

theorem act_iff (xs : List Spec) (source : Option Nat) (s : Scope) (m : Metric) (r : Nat) :
    classify xs source = .act s m r ↔ xs = [⟨some s, m⟩] ∧ source = some r := by
  cases xs with
  | nil => simp [classify]
  | cons x rest =>
    cases rest with
    | nil =>
      cases x with
      | mk scope metric =>
        cases scope <;> cases source <;> simp [classify, and_assoc]
    | cons y ys => simp [classify]

theorem conflict_holds (x y : Spec) (xs : List Spec) (source : Option Nat) :
    classify (x :: y :: xs) source = .hold .conflict := by
  cases x with
  | mk scope metric =>
    cases scope <;> simp [classify]

theorem unspecified_holds (m : Metric) (source : Option Nat) :
    classify [⟨none, m⟩] source = .hold .missingScope := by rfl

theorem unavailable_holds (s : Scope) (m : Metric) :
    classify [⟨some s, m⟩] none = .hold .missingSource := by rfl

theorem admitted_has_source (xs : List Spec) (source : Option Nat) (s : Scope) (m : Metric) (r : Nat)
    (h : classify xs source = .act s m r) : source = some r :=
  ((act_iff xs source s m r).mp h).2

#print axioms act_iff
#print axioms conflict_holds
#print axioms unspecified_holds
#print axioms unavailable_holds
#print axioms admitted_has_source
