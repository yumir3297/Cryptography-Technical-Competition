-------------------- MODULE DependencyCommitEvidence --------------------
EXTENDS Naturals
\* Honest issuance creates two observations of the same typed complete object.
\* Equality idealizes canonical encoding and authenticated identity; it says
\* nothing about arbitrary encodings or dishonest issuers. Consent is fixed.
Keys == {"policy", "task"}
Paths == {"direct", "root"}
None == <<>>
Root(p) == [kind |-> "CompleteDependencySet", scope |-> "scopeA", entries |-> p]
VARIABLES ver, authorityUp, rootUp, prepared, inline, payload, offeredRoot, frozen, audit, witnessed
vars == <<ver, authorityUp, rootUp, prepared, inline, payload, offeredRoot, frozen, audit, witnessed>>
Projection == [k \in Keys |-> ver[k]]
Init == /\ ver = [k \in Keys |-> 0]
 /\ authorityUp = TRUE /\ rootUp = TRUE /\ prepared = FALSE
 /\ inline = None /\ payload = None /\ offeredRoot = None
 /\ witnessed = [p \in Paths |-> FALSE]
 /\ frozen = [p \in Paths |-> None] /\ audit = [p \in Paths |-> None]
Prepare == /\ ~prepared /\ prepared' = TRUE
 /\ inline' = <<Projection>> /\ payload' = <<Projection>> /\ offeredRoot' = <<Root(Projection)>>
 /\ UNCHANGED <<ver, authorityUp, rootUp, frozen, audit, witnessed>>
\* Same logical pre-state comparison; prior one-sided commits do not enter
\* these fresh decisions. A delayed path may face different current state.
Common == prepared /\ authorityUp
DirectFresh == Common /\ inline[1] = Projection
RootFresh == Common /\ rootUp /\ offeredRoot[1] = Root(payload[1]) /\ payload[1] = Projection
Accept(p) == /\ frozen[p] = None
 /\ (IF p = "direct" THEN DirectFresh ELSE RootFresh)
 /\ frozen' = [frozen EXCEPT ![p] = <<[scope |-> "scopeA", deps |-> (IF p = "direct" THEN inline[1] ELSE payload[1])]>>]
 /\ UNCHANGED <<ver, authorityUp, rootUp, prepared, inline, payload, offeredRoot, audit, witnessed>>
Advance == /\ ver["policy"] < 1 /\ ver' = [ver EXCEPT !["policy"] = @ + 1]
 /\ UNCHANGED <<authorityUp, rootUp, prepared, inline, payload, offeredRoot, frozen, audit, witnessed>>
ToggleRoot == /\ rootUp' = ~rootUp /\ UNCHANGED <<ver, authorityUp, prepared, inline, payload, offeredRoot, frozen, audit, witnessed>>
ToggleAuthority == /\ authorityUp' = ~authorityUp /\ UNCHANGED <<ver, rootUp, prepared, inline, payload, offeredRoot, frozen, audit, witnessed>>
\* The original reader remains authorized for scopeA; reading the retained
\* commit does not consult current authority or the external root directory.
Read(p) == /\ frozen[p] # None /\ audit[p] = None
 /\ audit' = [audit EXCEPT ![p] = frozen[p]]
 /\ witnessed' = [witnessed EXCEPT ![p] = (~rootUp /\ frozen[p][1].deps # Projection)]
 /\ UNCHANGED <<ver, authorityUp, rootUp, prepared, inline, payload, offeredRoot, frozen>>
Next == Prepare \/ (\E p \in Paths : Accept(p) \/ Read(p)) \/ Advance \/ ToggleRoot \/ ToggleAuthority
Spec == Init /\ [][Next]_vars
SameFresh == rootUp => (DirectFresh = RootFresh)
DualMatch == (frozen["direct"] # None /\ frozen["root"] # None) => frozen["direct"] = frozen["root"]
AuditSafe == \A p \in Paths : audit[p] # None => audit[p] = frozen[p]
TransitionSafety == /\ (prepared => /\ prepared' /\ inline' = inline /\ payload' = payload /\ offeredRoot' = offeredRoot)
 /\ (\A p \in Paths : frozen[p] # None => frozen'[p] = frozen[p])
 /\ (\A p \in Paths : audit[p] # None => audit'[p] = audit[p])
Safety == [][TransitionSafety]_vars
NoHistoricalWitness == ~(witnessed["direct"] /\ witnessed["root"])
=============================================================================
