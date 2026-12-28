inductive Kind where
  | external | agent | ownerFact | proposal | summary | credential
  deriving DecidableEq, Repr
structure Taint where
  external : Bool
  agent : Bool
  derived : Bool
  deriving DecidableEq, Repr
def clean : Taint := ⟨false,false,false⟩
def union (a b : Taint) : Taint := ⟨a.external || b.external,a.agent || b.agent,a.derived || b.derived⟩
def merge : List Taint → Taint
  | [] => clean
  | t::ts => union t (merge ts)
def admission (k : Kind) (parents : List Taint) : Option Taint :=
  if k = .credential ∨ (k = .summary ↔ parents = []) then none
  else
    let base := match k with
      | .external | .proposal => ⟨true,false,false⟩
      | .agent => ⟨false,true,false⟩
      | _ => clean
    let t := union base (merge parents)
    some (if k = .summary then {t with derived := t.derived || t.external || t.agent} else t)
def factual (k : Kind) (t : Taint) : Bool := decide (k = .ownerFact ∧ t = clean)
structure Binding where
  scope : Nat
  epoch : Nat
  node : Nat
  digest : Nat
  payload : Nat
  deriving DecidableEq, Repr
def eligible (k : Kind) (current grant : Binding) (auth read semantic : Bool) : Bool :=
  decide (k = .proposal) && decide (current.epoch ≠ 0) && auth &&
  decide (current.scope = grant.scope) && decide (current.epoch = grant.epoch) &&
  decide (current.node = grant.node) && decide (current.digest = grant.digest) &&
  decide (current.payload = grant.payload) && read && semantic

theorem eligible_iff (k : Kind) (c g : Binding) (a r s : Bool) :
    eligible k c g a r s = true ↔
      k = .proposal ∧ c.epoch ≠ 0 ∧ a = true ∧
      c.scope = g.scope ∧ c.epoch = g.epoch ∧ c.node = g.node ∧ c.digest = g.digest ∧
      c.payload = g.payload ∧ r = true ∧ s = true := by
  simp [eligible, Bool.and_eq_true, and_assoc]
theorem stale_denied (k : Kind) (c g : Binding) (a r s : Bool)
    (h : c.epoch ≠ g.epoch) : eligible k c g a r s = false := by
  simp [eligible,h]
theorem credential_discard (p : List Taint) : admission .credential p = none := by
  simp [admission]
theorem factual_iff (k : Kind) (t : Taint) : factual k t = true ↔ k = .ownerFact ∧ t = clean := by
  simp [factual]
theorem merge_external (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.external = true) : (merge p).external = true := by
  induction p with
  | nil => simp at h
  | cons x xs ih =>
    simp only [List.mem_cons] at h
    rcases h with h | h
    · subst x; simp [merge, union, ht]
    · simp [merge, union, ih h]
theorem merge_agent (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.agent = true) : (merge p).agent = true := by
  induction p with
  | nil => simp at h
  | cons x xs ih =>
    simp only [List.mem_cons] at h
    rcases h with h | h
    · subst x; simp [merge, union, ht]
    · simp [merge, union, ih h]
theorem merge_derived (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.derived = true) : (merge p).derived = true := by
  induction p with
  | nil => simp at h
  | cons x xs ih =>
    simp only [List.mem_cons] at h
    rcases h with h | h
    · subst x; simp [merge, union, ht]
    · simp [merge, union, ih h]
theorem summary_external (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.external = true) :
    ∃ o, admission .summary p = some o ∧ o.external = true ∧ o.derived = true := by
  have hn : p ≠ [] := by intro e; simp [e] at h
  simp [admission, hn, clean, union, merge_external p t h ht]
theorem summary_agent (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.agent = true) :
    ∃ o, admission .summary p = some o ∧ o.agent = true ∧ o.derived = true := by
  have hn : p ≠ [] := by intro e; simp [e] at h
  simp [admission, hn, clean, union, merge_agent p t h ht]
theorem summary_derived (p : List Taint) (t : Taint)
    (h : t ∈ p) (ht : t.derived = true) :
    ∃ o, admission .summary p = some o ∧ o.derived = true := by
  have hn : p ≠ [] := by intro e; simp [e] at h
  simp [admission, hn, clean, union, merge_derived p t h ht]
#print axioms eligible_iff
#print axioms stale_denied
#print axioms credential_discard
#print axioms factual_iff
#print axioms merge_external
#print axioms merge_agent
#print axioms merge_derived
#print axioms summary_external
#print axioms summary_agent
#print axioms summary_derived
