------------------------------- MODULE Fence -------------------------------
EXTENDS Naturals, FiniteSets
CONSTANTS Workers, MaxEpoch, Unsafe, Split
VARIABLES epoch, owner, token, proof, effect, receipt, publisher, publishedProof
vars == <<epoch, owner, token, proof, effect, receipt, publisher, publishedProof>>
Init ==
  /\ epoch = 0
  /\ owner = "none"
  /\ token = [w \in Workers |-> 0]
  /\ proof = [w \in Workers |-> 0]
  /\ effect = 0
  /\ receipt = 0
  /\ publisher = "none"
  /\ publishedProof = 0
Claim(w) ==
  /\ owner = "none" /\ epoch < MaxEpoch /\ effect = 0
  /\ epoch' = epoch + 1 /\ owner' = w
  /\ token' = [token EXCEPT ![w] = epoch + 1]
  /\ UNCHANGED <<proof, effect, receipt, publisher, publishedProof>>
Expire ==
  /\ owner # "none" /\ effect = 0
  /\ owner' = "none"
  /\ UNCHANGED <<epoch, token, proof, effect, receipt, publisher, publishedProof>>
Verify(w) ==
  /\ owner = w /\ token[w] = epoch /\ epoch # 0 /\ effect = 0
  /\ proof' = [proof EXCEPT ![w] = token[w]]
  /\ UNCHANGED <<epoch, owner, token, effect, receipt, publisher, publishedProof>>
Publish(w) ==
  /\ effect = 0 /\ token[w] # 0 /\ proof[w] = token[w]
  /\ (Unsafe \/ (owner = w /\ token[w] = epoch))
  /\ effect' = token[w]
  /\ receipt' = IF Split THEN 0 ELSE token[w]
  /\ publisher' = w /\ publishedProof' = proof[w]
  /\ UNCHANGED <<epoch, owner, token, proof>>
Next ==
  \/ \E w \in Workers: Claim(w) \/ Verify(w) \/ Publish(w)
  \/ Expire
Spec == Init /\ [][Next]_vars
TypeOK ==
  /\ epoch \in 0..MaxEpoch
  /\ owner \in Workers \cup {"none"}
  /\ token \in [Workers -> 0..MaxEpoch]
  /\ proof \in [Workers -> 0..MaxEpoch]
  /\ effect \in 0..MaxEpoch /\ receipt \in 0..MaxEpoch
  /\ publisher \in Workers \cup {"none"}
  /\ publishedProof \in 0..MaxEpoch
NoStale == effect = 0 \/ (effect = epoch /\ publisher = owner)
AtomicReceipt == effect = receipt
NoUnverified == effect = 0 \/ (publishedProof = effect /\ publisher \in Workers)
=============================================================================
