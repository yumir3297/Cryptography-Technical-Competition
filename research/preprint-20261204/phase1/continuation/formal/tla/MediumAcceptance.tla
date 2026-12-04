------------------------- MODULE MediumAcceptance -------------------------
EXTENDS Naturals, FiniteSets, Sequences

CONSTANTS Ops, Scopes, Deps, Revs
VARIABLES current, published, available, prepared, accepted, reviewRequired,
          history, nextSeq
vars == <<current, published, available, prepared, accepted, reviewRequired,
          history, nextSeq>>

Scope(op) == IF op = "opA" THEN "scopeA" ELSE IF op = "opB" THEN "scopeB" ELSE "scopeA"
Required(op) == IF op = "opA" THEN {"TASK", "POLICY"}
                ELSE IF op = "opB" THEN {"POLICY", "EVIDENCE"}
                ELSE {"TASK", "POLICY", "EVIDENCE", "PROFILE"}

Event == [kind : {"publish", "revoke", "recover", "review", "prepare", "accept"},
          op : Ops, dep : Deps, rev : Revs, avail : BOOLEAN, review : BOOLEAN,
          seq : Nat, snapshot : [Deps -> Revs],
          availSnapshot : [Deps -> BOOLEAN]]
Ticket == [op : Ops, scope : Scopes, deps : SUBSET Deps,
           snapshot : [Deps -> Revs], policy : Revs,
           reviewRequired : BOOLEAN, seq : Nat]
Witness == [op : Ops, scope : Scopes, deps : SUBSET Deps,
            snapshot : [Deps -> Revs], policy : Revs,
            reviewRequired : BOOLEAN, seq : Nat]

Init == /\ current = [d \in Deps |-> 0]
        /\ published = [d \in Deps |-> <<0>>]
        /\ available = [d \in Deps |-> <<TRUE>>]
        /\ prepared = [op \in Ops |-> <<>>]
        /\ accepted = [op \in Ops |-> <<>>]
        /\ reviewRequired = FALSE
        /\ history = <<>>
        /\ nextSeq = 0

Publish(d, r) ==
  /\ d \in Deps /\ r \in Revs /\ current[d] < r
  /\ current' = [current EXCEPT ![d] = r]
  /\ published' = [published EXCEPT ![d] = Append(@, r)]
  /\ history' = Append(history, [kind |-> "publish", op |-> (CHOOSE o \in Ops : TRUE),
       dep |-> d, rev |-> r, avail |-> available[d][Len(available[d])],
       review |-> reviewRequired, seq |-> nextSeq, snapshot |-> current,
       availSnapshot |-> [x \in Deps |-> available[x][Len(available[x])]]])
  /\ UNCHANGED <<available, prepared, accepted, reviewRequired>>
  /\ nextSeq' = nextSeq + 1

Revoke(d) ==
  /\ d \in Deps /\ available[d][Len(available[d])] = TRUE
  /\ available' = [available EXCEPT ![d] = Append(@, FALSE)]
  /\ history' = Append(history, [kind |-> "revoke", op |-> (CHOOSE o \in Ops : TRUE),
       dep |-> d, rev |-> current[d], avail |-> FALSE, review |-> reviewRequired,
       seq |-> nextSeq, snapshot |-> current,
       availSnapshot |-> [x \in Deps |-> available[x][Len(available[x])]]])
  /\ UNCHANGED <<current, published, prepared, accepted, reviewRequired>>
  /\ nextSeq' = nextSeq + 1

Recover(d) ==
  /\ d \in Deps /\ available[d][Len(available[d])] = FALSE
  /\ available' = [available EXCEPT ![d] = Append(@, TRUE)]
  /\ history' = Append(history, [kind |-> "recover", op |-> (CHOOSE o \in Ops : TRUE),
       dep |-> d, rev |-> current[d], avail |-> TRUE, review |-> reviewRequired,
       seq |-> nextSeq, snapshot |-> current,
       availSnapshot |-> [x \in Deps |-> available[x][Len(available[x])]]])
  /\ UNCHANGED <<current, published, prepared, accepted, reviewRequired>>
  /\ nextSeq' = nextSeq + 1

SetReview(flag) ==
  /\ flag \in BOOLEAN /\ flag # reviewRequired
  /\ reviewRequired' = flag
  /\ history' = Append(history, [kind |-> "review", op |-> (CHOOSE o \in Ops : TRUE),
       dep |-> (CHOOSE d \in Deps : TRUE), rev |-> current[(CHOOSE d \in Deps : TRUE)],
       avail |-> TRUE, review |-> flag, seq |-> nextSeq, snapshot |-> current,
       availSnapshot |-> [x \in Deps |-> available[x][Len(available[x])]]])
  /\ UNCHANGED <<current, published, available, prepared, accepted>>
  /\ nextSeq' = nextSeq + 1

Prepare(op) ==
  /\ op \in Ops /\ prepared[op] = <<>>
  /\ \A d \in Required(op): available[d][Len(available[d])] = TRUE
  /\ LET snap == [d \in Deps |-> current[d]]
         av == [d \in Deps |-> available[d][Len(available[d])]]
         ticket == [op |-> op, scope |-> Scope(op), deps |-> Required(op),
                    snapshot |-> snap, policy |-> current["POLICY"],
                    reviewRequired |-> reviewRequired, seq |-> nextSeq]
     IN /\ prepared' = [prepared EXCEPT ![op] = <<ticket>>]
        /\ history' = Append(history, [kind |-> "prepare", op |-> op,
             dep |-> (CHOOSE d \in Deps : TRUE), rev |-> current[(CHOOSE d \in Deps : TRUE)],
             avail |-> TRUE, review |-> reviewRequired, seq |-> nextSeq,
             snapshot |-> snap, availSnapshot |-> av])
  /\ UNCHANGED <<current, published, available, accepted, reviewRequired>>
  /\ nextSeq' = nextSeq + 1

Accept(op) ==
  /\ op \in Ops /\ prepared[op] # <<>> /\ accepted[op] = <<>>
  /\ LET t == prepared[op][1]
     IN /\ \A d \in t.deps: available[d][Len(available[d])] = TRUE
        /\ \A d \in t.deps: current[d] = t.snapshot[d]
        /\ current["POLICY"] = t.policy
        /\ reviewRequired = t.reviewRequired
        /\ accepted' = [accepted EXCEPT ![op] = Append(@,
             [op |-> op, scope |-> t.scope, deps |-> t.deps,
              snapshot |-> t.snapshot, policy |-> t.policy,
              reviewRequired |-> t.reviewRequired, seq |-> nextSeq])]
        /\ history' = Append(history, [kind |-> "accept", op |-> op,
             dep |-> (CHOOSE d \in Deps : TRUE), rev |-> current[(CHOOSE d \in Deps : TRUE)],
             avail |-> TRUE, review |-> reviewRequired, seq |-> nextSeq,
             snapshot |-> t.snapshot,
             availSnapshot |-> [d \in Deps |-> available[d][Len(available[d])]]])
  /\ UNCHANGED <<current, published, available, prepared, reviewRequired>>
  /\ nextSeq' = nextSeq + 1

Next == (\E d \in Deps, r \in Revs: Publish(d, r))
         \/ (\E d \in Deps: Revoke(d) \/ Recover(d))
         \/ (\E flag \in BOOLEAN: SetReview(flag))
         \/ (\E op \in Ops: Prepare(op) \/ Accept(op))
Spec == Init /\ [][Next]_vars

TypeOK == /\ current \in [Deps -> Revs]
          /\ published \in [Deps -> Seq(Revs)]
          /\ available \in [Deps -> Seq(BOOLEAN)]
          /\ prepared \in [Ops -> Seq(Ticket)]
          /\ accepted \in [Ops -> Seq(Witness)]
          /\ reviewRequired \in BOOLEAN
          /\ history \in Seq(Event)
          /\ nextSeq \in Nat

Before(s) == {i \in 1..Len(history) : history[i].seq < s}
Last(S) == CHOOSE i \in S : \A j \in S : history[i].seq >= history[j].seq
ReplayAvailable(d, s) == LET S == {i \in Before(s) : history[i].dep = d /\
                                      (history[i].kind = "revoke" \/ history[i].kind = "recover")}
                          IN IF S = {} THEN TRUE ELSE history[Last(S)].avail
ReplayValue(d, s) == LET S == {i \in Before(s) : history[i].dep = d /\ history[i].kind = "publish"}
                      IN IF S = {} THEN 0 ELSE history[Last(S)].rev
ReplayReview(s) == LET S == {i \in Before(s) : history[i].kind = "review"}
                  IN IF S = {} THEN FALSE ELSE history[Last(S)].review

NoCrossScope == \A op \in Ops : \A i \in 1..Len(accepted[op]) :
  accepted[op][i].scope = Scope(op)
NoIncompleteDependencyAccept ==
  \A op \in Ops : \A i \in 1..Len(accepted[op]) :
    accepted[op][i].deps = Required(op)
PreparedFresh == \A op \in Ops : \A i \in 1..Len(accepted[op]) :
  accepted[op][i].snapshot = prepared[op][1].snapshot
ReviewVersionBound == \A op \in Ops : \A i \in 1..Len(accepted[op]) :
  accepted[op][i].policy = prepared[op][1].policy /\
  accepted[op][i].reviewRequired = prepared[op][1].reviewRequired
HistoricalReplay ==
  \A op \in Ops : \A i \in 1..Len(accepted[op]) :
    \A d \in accepted[op][i].deps :
      ReplayAvailable(d, accepted[op][i].seq) /\
      ReplayValue(d, accepted[op][i].seq) = accepted[op][i].snapshot[d]
HistoricalReviewReplay ==
  \A op \in Ops : \A i \in 1..Len(accepted[op]) :
    ReplayReview(accepted[op][i].seq) = accepted[op][i].reviewRequired
Bounded == Len(history) < 6
Safety == TypeOK /\ NoCrossScope /\ PreparedFresh /\ ReviewVersionBound /\
          HistoricalReplay /\ HistoricalReviewReplay
=============================================================================
