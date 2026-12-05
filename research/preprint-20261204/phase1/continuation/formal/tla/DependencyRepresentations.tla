---------------------- MODULE DependencyRepresentations ----------------------
EXTENDS Naturals

CONSTANTS Required, Identity, Revisions
VARIABLES current, readable, rootReadable, packet
vars == <<current, readable, rootReadable, packet>>

\* Each root token stands for the authenticated identity of one typed object.
\* Structural equality idealizes canonical encoding and hash injectivity.
Root(deps, ctx) == [kind |-> "CompleteDependencySet", context |-> ctx, entries |-> deps]
Packet == [context : {"expected", "other"},
           authorized : BOOLEAN, coverageKnown : BOOLEAN, approved : BOOLEAN,
           entries : SUBSET (Identity \X Revisions)]
Entries(versionMap) == {<<key, versionMap[key]>> : key \in Required}

Init ==
  /\ current = [key \in Identity |-> 0]
  /\ readable = Identity
  /\ rootReadable \in BOOLEAN
  /\ packet \in Packet

Publish(key, rev) ==
  /\ current[key] < rev
  /\ current' = [current EXCEPT ![key] = rev]
  /\ UNCHANGED <<readable, rootReadable, packet>>

Next ==
  \/ \E key \in Identity, rev \in Revisions : Publish(key, rev)
  \/ \E key \in Identity :
       /\ readable' = IF key \in readable THEN readable \ {key} ELSE readable \cup {key}
       /\ UNCHANGED <<current, rootReadable, packet>>
  \/ /\ rootReadable' = ~rootReadable
     /\ UNCHANGED <<current, readable, packet>>

Spec == Init /\ [][Next]_vars

Reference ==
  CASE ~packet.authorized \/ packet.context # "expected" -> "REJECT"
    [] ~packet.coverageKnown -> "UNKNOWN"
    [] ~packet.approved -> "REJECT"
    [] ~(Required \subseteq readable) -> "UNKNOWN"
    [] OTHER -> IF packet.entries = Entries(current) THEN "ACCEPT" ELSE "REJECT"

CheckEntries(entries) ==
  IF {pair[1] : pair \in entries} # Required THEN "REJECT"
  ELSE IF \A pair \in entries : pair[2] = current[pair[1]] /\
             (\A other \in entries : pair[1] = other[1] => pair[2] = other[2])
       THEN "ACCEPT"
       ELSE "REJECT"

\* Candidate status precedence agrees for authority uncertainty. Candidate
\* checks use an independently chosen Required set, not a declared key list.
CommonPrefix ==
  CASE ~packet.authorized \/ packet.context # "expected" -> "REJECT"
    [] ~packet.coverageKnown -> "UNKNOWN"
    [] ~packet.approved -> "REJECT"
    [] ~(Required \subseteq readable) -> "UNKNOWN"
    [] OTHER -> "READY"

DirectDecision ==
  IF CommonPrefix = "READY" THEN CheckEntries(packet.entries) ELSE CommonPrefix

\* RootObject and SignedReference are different observations over the same
\* set. The model assumes an honest explicit commitment to the full object.
RootObject == Root(packet.entries, packet.context)
SignedReference == Root(packet.entries, packet.context)
RootDecision ==
  IF CommonPrefix # "READY" THEN CommonPrefix
  ELSE IF ~rootReadable THEN "UNKNOWN"
  ELSE IF SignedReference # RootObject \/ RootObject.kind # "CompleteDependencySet"
          \/ RootObject.context # "expected"
       THEN "REJECT"
       ELSE CheckEntries(RootObject.entries)

LocalDecision ==
  IF packet.authorized /\ packet.context = "expected" /\ packet.approved
  THEN "ACCEPT"
  ELSE "REJECT"

DirectMatchesReference == DirectDecision = Reference
ReadableRootMatchesReference == rootReadable => RootDecision = Reference
UnreadableRootDoesNotAuthorize == ~rootReadable => RootDecision # "ACCEPT"

NoRootOutageDifference ==
  ~ (~rootReadable /\ Reference = "ACCEPT" /\ RootDecision = "UNKNOWN")

NoLocalOveracceptance ==
  ~ (LocalDecision = "ACCEPT" /\ packet.coverageKnown /\ Required \subseteq readable
     /\ packet.entries = {<<key, 0>> : key \in Required} /\ current["policy"] > 0
     /\ Reference = "REJECT")

=============================================================================
