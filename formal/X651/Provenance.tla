----------------------------- MODULE Provenance -----------------------------
EXTENDS Naturals, FiniteSets
CONSTANTS Workers, Variant
VARIABLES event, projection, req, readOK, admitted, owner, published, cert, replayed, bad
vars == <<event, projection, req, readOK, admitted, owner, published, cert, replayed, bad>>
None == "none"
Anchor == "original"
Current == event = admitted /\ projection = event /\ req
Init ==
  /\ event = Anchor /\ projection = Anchor /\ req = TRUE /\ readOK = TRUE
  /\ admitted = None /\ owner = None /\ published = FALSE
  /\ cert = None /\ replayed = FALSE /\ bad = {}
Admit ==
  /\ admitted = None /\ owner = None /\ readOK
  /\ event = projection /\ req
  /\ (Variant = "no_anchor" \/ event = Anchor)
  /\ admitted' = event
  /\ UNCHANGED <<event, projection, req, readOK, owner, published, cert, replayed, bad>>
SourceFree == owner = None \/ Variant = "no_source_lock"
ChangeProjection ==
  /\ SourceFree /\ projection = Anchor
  /\ projection' = "changed"
  /\ UNCHANGED <<event, req, readOK, admitted, owner, published, cert, replayed, bad>>
RewriteCoherently ==
  /\ SourceFree /\ event = Anchor
  /\ event' = "changed" /\ projection' = "changed"
  /\ UNCHANGED <<req, readOK, admitted, owner, published, cert, replayed, bad>>
DropRequirement ==
  /\ SourceFree /\ req /\ req' = FALSE
  /\ UNCHANGED <<event, projection, readOK, admitted, owner, published, cert, replayed, bad>>
Revoke ==
  /\ readOK /\ (owner = None \/ Variant = "no_grant_lock")
  /\ readOK' = FALSE
  /\ UNCHANGED <<event, projection, req, admitted, owner, published, cert, replayed, bad>>
Begin(w) ==
  /\ owner = None /\ admitted # None /\ readOK
  /\ (Current \/ Variant = "projection_only")
  /\ ~replayed
  /\ owner' = w
  /\ UNCHANGED <<event, projection, req, readOK, admitted, published, cert, replayed, bad>>
Crash ==
  /\ owner # None /\ owner' = None
  /\ published' = IF Variant = "partial" THEN TRUE ELSE published
  /\ UNCHANGED <<event, projection, req, readOK, admitted, cert, replayed, bad>>
Commit ==
  /\ owner # None
  /\ owner' = None /\ published' = TRUE
  /\ cert' = IF published THEN cert ELSE admitted
  /\ replayed' = published
  /\ bad' = bad
      \cup (IF admitted # Anchor THEN {"untrusted"} ELSE {})
      \cup (IF ~Current THEN {"source"} ELSE {})
      \cup (IF ~readOK THEN {"grant"} ELSE {})
  /\ UNCHANGED <<event, projection, req, readOK, admitted>>
Next ==
  \/ Admit \/ ChangeProjection \/ RewriteCoherently \/ DropRequirement \/ Revoke
  \/ \E w \in Workers: Begin(w)
  \/ Crash \/ Commit
Spec == Init /\ [][Next]_vars
TypeOK ==
  /\ event \in {Anchor, "changed"} /\ projection \in {Anchor, "changed"} /\ req \in BOOLEAN
  /\ readOK \in BOOLEAN /\ admitted \in {None, Anchor, "changed"}
  /\ owner \in Workers \cup {None} /\ published \in BOOLEAN
  /\ cert \in {None, Anchor, "changed"} /\ replayed \in BOOLEAN
  /\ bad \subseteq {"untrusted", "source", "grant"}
NoUntrustedRelease == "untrusted" \notin bad
NoSourceSubstitution == "source" \notin bad
NoRevokedRelease == "grant" \notin bad
AtomicCertificate == published <=> cert # None
ImmutableBinding == cert # None => cert = admitted
ReplayHasCertificate == replayed => published /\ cert # None
=============================================================================
