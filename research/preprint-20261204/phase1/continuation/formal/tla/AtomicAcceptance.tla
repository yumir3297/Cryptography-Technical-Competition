-------------------------- MODULE AtomicAcceptance --------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Ops, Ctx, Deps, Vals
VARIABLES current, available, log, accepted, nextSeq
vars == <<current, available, log, accepted, nextSeq>>

Context(op) == IF op = "opA" THEN "ctxA" ELSE "ctxB"
Required(op) == IF op = "opA" THEN {"TASK", "POLICY"} ELSE {"POLICY", "EVIDENCE"}
Event == [kind : {"publish", "revoke", "recover", "unknown", "accept"},
          op : Ops, dep : Deps, val : Vals, seq : Nat, snapshot : [Deps -> Vals]]
Witness == [op : Ops, context : Ctx, deps : SUBSET Deps,
            snapshot : [Deps -> Vals], seq : Nat]

Init == /\ current = [d \in Deps |-> 0]
        /\ available = [d \in Deps |-> TRUE]
        /\ log = <<>>
        /\ accepted = [op \in Ops |-> <<>>]
        /\ nextSeq = 0

Publish(d, v) ==
  /\ d \in Deps /\ v \in Vals /\ current[d] # v
  /\ current' = [current EXCEPT ![d] = v]
  /\ log' = Append(log, [kind |-> "publish", op |-> CHOOSE o \in Ops : TRUE,
      dep |-> d, val |-> v, seq |-> nextSeq, snapshot |-> current])
  /\ nextSeq' = nextSeq + 1 /\ UNCHANGED <<available, accepted>>

Revoke(d) ==
  /\ d \in Deps /\ available[d]
  /\ available' = [available EXCEPT ![d] = FALSE]
  /\ log' = Append(log, [kind |-> "revoke", op |-> CHOOSE o \in Ops : TRUE,
      dep |-> d, val |-> current[d], seq |-> nextSeq, snapshot |-> current])
  /\ nextSeq' = nextSeq + 1 /\ UNCHANGED <<current, accepted>>

Recover(d) ==
  /\ d \in Deps /\ ~available[d]
  /\ available' = [available EXCEPT ![d] = TRUE]
  /\ log' = Append(log, [kind |-> "recover", op |-> CHOOSE o \in Ops : TRUE,
      dep |-> d, val |-> current[d], seq |-> nextSeq, snapshot |-> current])
  /\ nextSeq' = nextSeq + 1 /\ UNCHANGED <<current, accepted>>

UnknownRead(op, d) ==
  /\ op \in Ops /\ d \in Deps /\ ~available[d]
  /\ log' = Append(log, [kind |-> "unknown", op |-> op, dep |-> d,
      val |-> current[d], seq |-> nextSeq, snapshot |-> current])
  /\ nextSeq' = nextSeq + 1 /\ UNCHANGED <<current, available, accepted>>

Accept(op) ==
  /\ op \in Ops /\ accepted[op] = <<>>
  /\ \A d \in Required(op): available[d]
  /\ LET snap == current
         w == [op |-> op, context |-> Context(op), deps |-> Required(op),
               snapshot |-> snap, seq |-> nextSeq]
     IN /\ accepted' = [accepted EXCEPT ![op] = <<w>>]
        /\ log' = Append(log, [kind |-> "accept", op |-> op,
             dep |-> CHOOSE d \in Deps : TRUE, val |-> 0,
             seq |-> nextSeq, snapshot |-> snap])
  /\ nextSeq' = nextSeq + 1 /\ UNCHANGED <<current, available>>

Next == (\E d \in Deps, v \in Vals : Publish(d, v))
         \/ (\E d \in Deps : Revoke(d) \/ Recover(d))
         \/ (\E op \in Ops, d \in Deps : UnknownRead(op, d))
         \/ (\E op \in Ops : Accept(op))
Spec == Init /\ [][Next]_vars

TypeOK == /\ current \in [Deps -> Vals]
          /\ available \in [Deps -> BOOLEAN]
          /\ log \in Seq(Event)
          /\ accepted \in [Ops -> Seq(Witness)]
          /\ nextSeq \in Nat

Witnesses(op) == {accepted[op][i] : i \in 1..Len(accepted[op])}

Prior(d, s) == {i \in 1..Len(log) : log[i].dep = d /\ log[i].seq < s
                                      /\ (log[i].kind = "revoke" \/ log[i].kind = "recover")}
PriorPublish(d, s) == {i \in 1..Len(log) : log[i].dep = d /\ log[i].seq < s
                                              /\ log[i].kind = "publish"}
LastPrior(d, s) == CHOOSE i \in Prior(d, s) :
  \A j \in Prior(d, s) : log[j].seq <= log[i].seq
LastPublish(d, s) == CHOOSE i \in PriorPublish(d, s) :
  \A j \in PriorPublish(d, s) : log[j].seq <= log[i].seq
HistAvailable(d, s) == IF Prior(d, s) = {} THEN TRUE
                       ELSE log[LastPrior(d, s)].kind # "revoke"
HistValue(d, s) == IF PriorPublish(d, s) = {} THEN 0
                   ELSE log[LastPublish(d, s)].val

Bounded == nextSeq < 6

NoCrossContextAccept == \A op \in Ops : \A w \in Witnesses(op) : w.context = Context(op)
NoIncompleteDependencyAccept == \A op \in Ops : \A w \in Witnesses(op) : w.deps = Required(op)
AtomicHistoricalSnapshot ==
  \A op \in Ops : \A w \in Witnesses(op) :
    \A d \in Required(op) : HistAvailable(d, w.seq) /\ w.snapshot[d] = HistValue(d, w.seq)
AcceptLogAgreement == \A op \in Ops : \A w \in Witnesses(op) :
  \E i \in 1..Len(log) : log[i].kind = "accept" /\ log[i].op = op
    /\ log[i].seq = w.seq /\ log[i].snapshot = w.snapshot
AtMostOneWitness == \A op \in Ops : Len(accepted[op]) <= 1
Safety == TypeOK /\ NoCrossContextAccept /\ NoIncompleteDependencyAccept
           /\ AtomicHistoricalSnapshot /\ AcceptLogAgreement
           /\ AtMostOneWitness
=============================================================================
