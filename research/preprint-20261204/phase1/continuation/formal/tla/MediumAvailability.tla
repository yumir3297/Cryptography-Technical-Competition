------------------------- MODULE MediumAvailability -------------------------
EXTENDS MediumAcceptance
\* Revoke/Recover model only evidence read availability, not credential revocation.
AvailabilityNext ==
  \/ /\ current["POLICY"] < 2
     /\ Publish("POLICY", current["POLICY"] + 1)
  \/ /\ ~reviewRequired /\ SetReview(TRUE)
  \/ /\ Len(available["EVIDENCE"]) = 1 /\ Revoke("EVIDENCE")
  \/ /\ Len(available["EVIDENCE"]) = 2 /\ Recover("EVIDENCE")
  \/ \E op \in Ops : Prepare(op) \/ Accept(op)
AvailabilitySpec == Init /\ [][AvailabilityNext]_vars
AvailabilityBound == Len(history) <= 11
JointWitness ==
 /\ \E i \in 1..Len(history) :
      /\ history[i].kind = "accept" /\ history[i].op = "opA"
      /\ ~history[i].availSnapshot["EVIDENCE"]
      /\ history[i].snapshot["POLICY"] = 0
      /\ \E p, q, r, a \in 1..Len(history) :
           /\ history[p].kind = "publish" /\ history[p].rev = 1
           /\ history[q].kind = "publish" /\ history[q].rev = 2
           /\ history[r].kind = "review" /\ history[r].review
           /\ history[a].kind = "recover" /\ history[a].dep = "EVIDENCE"
           /\ i < p /\ p < q /\ q < r
           /\ \A op \in {"opB", "opC"} :
                /\ Len(accepted[op]) = 1
                /\ accepted[op][1].policy = 2
                /\ accepted[op][1].reviewRequired
                /\ history[r].seq < accepted[op][1].seq
                /\ history[a].seq < accepted[op][1].seq
NoJointWitness == ~JointWitness
\* At the down state, the ticket is current and all other acceptance guards hold.
DownReady ==
 /\ Len(prepared["opB"]) = 1 /\ Len(accepted["opB"]) = 0
 /\ ~available["EVIDENCE"][Len(available["EVIDENCE"])]
 /\ LET t == prepared["opB"][1] IN
      /\ \A d \in t.deps \ {"EVIDENCE"} : available[d][Len(available[d])]
      /\ \A d \in t.deps : current[d] = t.snapshot[d]
      /\ current["POLICY"] = t.policy
      /\ reviewRequired = t.reviewRequired
NoDownReady == ~DownReady
\* Replay the outage immediately after its event, and match the same ticket to acceptance.
RecoveredTicket ==
 /\ Len(prepared["opB"]) = 1 /\ Len(accepted["opB"]) = 1
 /\ \E i, j \in 1..Len(history) :
      /\ history[i].kind = "revoke" /\ history[i].dep = "EVIDENCE"
      /\ history[j].kind = "recover" /\ history[j].dep = "EVIDENCE"
      /\ prepared["opB"][1].seq < history[i].seq
      /\ history[i].seq < history[j].seq
      /\ history[j].seq < accepted["opB"][1].seq
      /\ \A d \in Required("opB") : history[i].snapshot[d] = prepared["opB"][1].snapshot[d]
      /\ history[i].review = prepared["opB"][1].reviewRequired
      /\ accepted["opB"][1].snapshot = prepared["opB"][1].snapshot
NoRecoveredTicket == ~RecoveredTicket
=============================================================================
