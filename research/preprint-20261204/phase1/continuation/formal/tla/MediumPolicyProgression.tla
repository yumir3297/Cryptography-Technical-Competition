----------------------- MODULE MediumPolicyProgression -----------------------
EXTENDS MediumAcceptance

\* Focused subgraph of MediumAcceptance for a three-candidate reachability
\* check. Authority availability stays at its initial value on this subgraph.
PolicyNext ==
  \/ (\E version \in Revs : Publish("POLICY", version))
  \/ (\E required \in BOOLEAN : SetReview(required))
  \/ (\E op \in Ops : Prepare(op) \/ Accept(op))

PolicySpec == Init /\ [][PolicyNext]_vars

PolicyHistoryBound == Len(history) <= 8

BeforeUpdateAccepted(op) ==
  IF Len(accepted[op]) = 1 THEN
    accepted[op][1].policy = 0 /\ ~accepted[op][1].reviewRequired
  ELSE FALSE

AfterUpdateAccepted(op) ==
  IF Len(accepted[op]) = 1 THEN
    accepted[op][1].policy = 1 /\ accepted[op][1].reviewRequired
  ELSE FALSE

ThreeAcceptedAcrossPolicyAndReview ==
  /\ BeforeUpdateAccepted("opA")
  /\ AfterUpdateAccepted("opB")
  /\ AfterUpdateAccepted("opC")
  /\ \E p, r \in 1..Len(history) :
       /\ history[p].kind = "publish" /\ history[p].dep = "POLICY" /\ history[p].rev = 1
       /\ history[r].kind = "review" /\ history[r].review
       /\ accepted["opA"][1].seq < history[p].seq
       /\ history[p].seq < history[r].seq
       /\ \A op \in {"opB", "opC"} :
            history[r].seq < prepared[op][1].seq
            /\ prepared[op][1].seq < accepted[op][1].seq

NoThreeAcceptedAcrossPolicyAndReview == ~ThreeAcceptedAcrossPolicyAndReview

=============================================================================
