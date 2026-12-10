----------------------- MODULE SharedReservationLifecycle -----------------------
EXTENDS DependencyLifecycle

CONSTANT Capacity
VARIABLE reserved

sharedVars == <<vars, reserved>>
InitShared == Init /\ reserved = 0

Holders == {o \in Ops : outbox[o] \in {"pending", "started"}}

AcceptShared(o) ==
 /\ reserved < Capacity
 /\ Accept(o)
 /\ reserved' = reserved + 1

CancelShared(o) ==
 /\ Cancel(o)
 /\ reserved' = reserved - 1

OtherStep ==
 \/ Publish
 \/ \E s \in {"active", "unknown", "revoked"} : Evidence(s)
 \/ \E o \in Ops :
      Prepare(o) \/ Rollback(o) \/ Fail(o) \/ Complete(o)
        \/ Read(o) \/ ClaimNew(o) \/ Retry(o)

NextShared ==
 \/ OtherStep /\ UNCHANGED reserved
 \/ \E o \in Ops : AcceptShared(o) \/ CancelShared(o)

SpecShared == InitShared /\ [][NextShared]_sharedVars

ReservationSafe ==
 /\ reserved \in 0..Capacity
 /\ reserved = Cardinality(Holders)

NoHandoffWitness ==
 ~(outbox["opA"] = "canceled" /\ outbox["opB"] = "started"
   /\ frozen["opA"][1].values["POLICY"].version = 0
   /\ frozen["opB"][1].values["POLICY"].version = 1
   /\ reserved = 1)

=============================================================================
