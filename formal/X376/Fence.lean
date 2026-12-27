structure ReleaseState where
  epoch : Nat
  owner : Option Nat
  effect : Option Nat
  receipt : Option Nat
  deriving DecidableEq, Repr

abbrev Eligible (s : ReleaseState) (w token proof : Nat) : Prop :=
  s.owner = some w ∧ s.epoch = token ∧ token ≠ 0 ∧ proof = token ∧ s.effect = none

def publish (s : ReleaseState) (w token proof : Nat) : Option ReleaseState :=
  if Eligible s w token proof then
    some { s with effect := some token, receipt := some token }
  else none

theorem accepted_requires (s out : ReleaseState) (w token proof : Nat)
    (h : publish s w token proof = some out) :
    Eligible s w token proof ∧ out.effect = some token ∧ out.receipt = some token := by
  unfold publish at h
  split at h
  · rename_i eligible
    injection h with eqOut
    subst out
    exact ⟨eligible, rfl, rfl⟩
  · simp at h

theorem stale_rejected (s : ReleaseState) (w token proof : Nat)
    (h : token ≠ s.epoch) : publish s w token proof = none := by
  simp [publish, Eligible, Ne.symm h]

theorem no_second_publication (s out : ReleaseState) (w token proof w2 token2 proof2 : Nat)
    (h : publish s w token proof = some out) :
    publish out w2 token2 proof2 = none := by
  have facts := accepted_requires s out w token proof h
  simp [publish, Eligible, facts.2.1]

#print axioms accepted_requires
#print axioms stale_rejected
#print axioms no_second_publication
