----------------------------- MODULE EffectRace -----------------------------
EXTENDS Naturals, Sequences, FiniteSets
CONSTANTS Workers, MaxAttempts, Variant
VARIABLES rev, readOK, writeOK, attempts, view, released, bad
vars == <<rev, readOK, writeOK, attempts, view, released, bad>>
Statuses == {"empty", "unknown", "pending", "aborted", "committed"}
Faults == {"retry", "dispatch", "commit", "release"}
Current == IF Len(attempts) = 0 THEN "empty" ELSE attempts[Len(attempts)]
CanWrite == rev /\ writeOK
CanRead == rev /\ readOK
Observation(status) == [generation |-> Len(attempts), status |-> status,
                         permitWrite |-> CanWrite, permitRead |-> CanRead]
Init ==
  /\ rev = TRUE /\ readOK = TRUE /\ writeOK = TRUE
  /\ attempts = <<>> /\ released = FALSE /\ bad = {}
  /\ view = [w \in Workers |-> Observation("unknown")]
Observe(w, s) ==
  /\ s \in {Current, "unknown"}
  /\ view' = [view EXCEPT ![w] = Observation(s)]
  /\ UNCHANGED <<rev, readOK, writeOK, attempts, released, bad>>
RevokeRead ==
  /\ readOK
  /\ readOK' = FALSE
  /\ UNCHANGED <<rev, writeOK, attempts, view, released, bad>>
RevokeWrite ==
  /\ writeOK
  /\ writeOK' = FALSE
  /\ UNCHANGED <<rev, readOK, attempts, view, released, bad>>
Revise ==
  /\ rev
  /\ rev' = FALSE
  /\ UNCHANGED <<readOK, writeOK, attempts, view, released, bad>>
Dispatch(w) ==
  /\ ~released /\ Len(attempts) < MaxAttempts
  /\ IF Variant = "stale_grant" THEN view[w].permitWrite ELSE CanWrite
  /\ Variant = "no_cas" \/ view[w].generation = Len(attempts)
  /\ view[w].status \in {"empty", "aborted"}
  /\ attempts' = Append(attempts, "pending")
  /\ bad' = bad \cup
       (IF Current \notin {"empty", "aborted"} THEN {"retry"} ELSE {}) \cup
       (IF ~CanWrite THEN {"dispatch"} ELSE {})
  /\ UNCHANGED <<rev, readOK, writeOK, view, released>>
Commit(i) ==
  /\ i \in DOMAIN attempts /\ attempts[i] = "pending"
  /\ Variant = "no_fence" \/ CanWrite
  /\ attempts' = [attempts EXCEPT ![i] = "committed"]
  /\ bad' = bad \cup (IF ~CanWrite THEN {"commit"} ELSE {})
  /\ UNCHANGED <<rev, readOK, writeOK, view, released>>
Abort(i) ==
  /\ i \in DOMAIN attempts /\ attempts[i] = "pending"
  /\ attempts' = [attempts EXCEPT ![i] = "aborted"]
  /\ UNCHANGED <<rev, readOK, writeOK, view, released, bad>>
Release(w) ==
  /\ ~released /\ view[w].status = "committed"
  /\ view[w].generation = Len(attempts)
  /\ IF Variant = "no_read" THEN rev ELSE CanRead
  /\ released' = TRUE
  /\ bad' = bad \cup (IF ~CanRead \/ Current # "committed" THEN {"release"} ELSE {})
  /\ UNCHANGED <<rev, readOK, writeOK, attempts, view>>
Next ==
  \/ RevokeRead \/ RevokeWrite \/ Revise
  \/ \E w \in Workers: (\E s \in Statuses: Observe(w,s)) \/ Dispatch(w) \/ Release(w)
  \/ \E i \in 1..MaxAttempts: Commit(i) \/ Abort(i)
Spec == Init /\ [][Next]_vars
TypeOK ==
  /\ rev \in BOOLEAN /\ readOK \in BOOLEAN /\ writeOK \in BOOLEAN
  /\ attempts \in UNION { [1..n -> {"pending","aborted","committed"}] : n \in 0..MaxAttempts}
  /\ view \in [Workers -> [generation: 0..MaxAttempts, status: Statuses,
                               permitWrite: BOOLEAN, permitRead: BOOLEAN]]
  /\ released \in BOOLEAN /\ bad \subseteq Faults
NoDuplicates == Cardinality({i \in DOMAIN attempts : attempts[i] = "committed"}) <= 1
NoUnsafeRetry == "retry" \notin bad
NoUnauthorizedDispatch == "dispatch" \notin bad
NoLateCommit == "commit" \notin bad
NoUnauthorizedRelease == "release" \notin bad
ReleaseHasEffect == released => \E i \in DOMAIN attempts: attempts[i] = "committed"
=============================================================================
