----------------------- MODULE SharedSettlementLifecycle -----------------------
EXTENDS SharedReservationLifecycle

VARIABLES spent, settlement

sharedSettlementVars == <<sharedVars, spent, settlement>>
Outcomes == {"succeeded", "failed-confirmed"}
InitSettlement ==
 /\ InitShared
 /\ spent = 0
 /\ settlement = [o \in Ops |-> "none"]

Finish(o, outcome) ==
 /\ outbox[o] = "started"
 /\ settlement[o] = "none"
 /\ outcome \in Outcomes
 /\ settlement' = [settlement EXCEPT ![o] = outcome]
 /\ reserved' = reserved - 1
 /\ spent' = spent + (IF outcome = "succeeded" THEN 1 ELSE 0)
 /\ UNCHANGED vars

NextSettlement ==
 \/ OtherStep /\ UNCHANGED <<reserved, spent, settlement>>
 \/ \E o \in Ops :
      \/ /\ reserved + spent < Capacity
         /\ AcceptShared(o)
         /\ UNCHANGED <<spent, settlement>>
      \/ CancelShared(o) /\ UNCHANGED <<spent, settlement>>
      \/ \E outcome \in Outcomes : Finish(o, outcome)

SpecSettlement == InitSettlement /\ [][NextSettlement]_sharedSettlementVars

SettlementSafe ==
 /\ settlement \in [Ops -> Outcomes \cup {"none"}]
 /\ reserved \in 0..Capacity /\ spent \in 0..Capacity
 /\ reserved + spent <= Capacity
 /\ reserved = Cardinality({o \in Holders : settlement[o] = "none"})
 /\ spent = Cardinality({o \in Ops : settlement[o] = "succeeded"})
 /\ \A o \in Ops : settlement[o] # "none" => claim[o] # None

SettlementImmutable ==
 [][\A o \in Ops : settlement[o] # "none" => settlement'[o] = settlement[o]]_sharedSettlementVars

NoFailureThenSuccess ==
 ~( settlement["opA"] = "failed-confirmed" /\ settlement["opB"] = "succeeded"
    /\ reserved = 0 /\ spent = 1 )

=============================================================================
