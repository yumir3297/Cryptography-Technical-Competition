------------------------- MODULE MediumWitness -------------------------
EXTENDS MediumAcceptance

\* Reachability predicates for the permitted POLICY update schedules.
PolicyPublish(i) == history[i].kind = "publish" /\ history[i].dep = "POLICY"
PrepareA(i) == history[i].kind = "prepare" /\ history[i].op = "opA"
AcceptA(i) == history[i].kind = "accept" /\ history[i].op = "opA"

PolicyThenAccept == \E p, q, a \in 1..Len(history):
  p < q /\ q < a /\ PolicyPublish(p) /\ PrepareA(q) /\ AcceptA(a)
AcceptThenPolicy == \E p, a \in 1..Len(history):
  p < a /\ PrepareA(p) /\ AcceptA(a) /\
  \E u \in (a+1)..Len(history): PolicyPublish(u)

NoPolicyThenAccept == ~PolicyThenAccept
NoAcceptThenPolicy == ~AcceptThenPolicy

TwoAcceptsAcrossPolicy ==
  \E a, b, u \in 1..Len(history):
    a < u /\ u < b /\
    history[a].kind = "accept" /\ history[a].op = "opA" /\
    PolicyPublish(u) /\
    history[b].kind = "accept" /\ history[b].op = "opB" /\
    history[a].snapshot["POLICY"] = 0 /\
    history[b].snapshot["POLICY"] = 1
NoTwoAcceptsAcrossPolicy == ~TwoAcceptsAcrossPolicy

\* These are intentionally weak reachability claims: the acceptance ticket
\* carries the historical POLICY revision and the ledger replay predicate
\* checks the event-time snapshot.
FrozenHistoricalSnapshot ==
  \A op \in Ops : \A i \in 1..Len(accepted[op]) :
    accepted[op][i].policy = accepted[op][i].snapshot["POLICY"]

WitnessSpec == Spec
=============================================================================
