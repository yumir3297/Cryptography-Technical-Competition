------------------------- MODULE MediumReprepare -------------------------
EXTENDS MediumAcceptance
(* Abstract transition model; retirement is candidate invalidation, not SQL deletion. *)
RetireStale(op) ==
  /\ op \in Ops /\ prepared[op] # <<>> /\ accepted[op] = <<>>
  /\ current["POLICY"] # prepared[op][1].policy
  /\ prepared' = [prepared EXCEPT ![op] = <<>>]
  /\ history' = Append(history, [kind |-> "invalidate", op |-> op, dep |-> "POLICY", rev |-> current["POLICY"], avail |-> TRUE, review |-> reviewRequired, seq |-> nextSeq, snapshot |-> current, availSnapshot |-> [d \in Deps |-> available[d][Len(available[d])]]])
  /\ UNCHANGED <<current, published, available, accepted, reviewRequired>>
  /\ nextSeq' = nextSeq + 1
ReprepareNext == Next \/ \E op \in Ops: RetireStale(op)
ReprepareSpec == Init /\ [][ReprepareNext]_vars
InvalidateEvent == [kind : {"invalidate"}, op : Ops, dep : Deps, rev : Revs,
                    avail : BOOLEAN, review : BOOLEAN, seq : Nat,
                    snapshot : [Deps -> Revs],
                    availSnapshot : [Deps -> BOOLEAN]]
ReprepareTypeOK == /\ current \in [Deps -> Revs]
                   /\ published \in [Deps -> Seq(Revs)]
                   /\ available \in [Deps -> Seq(BOOLEAN)]
                   /\ prepared \in [Ops -> Seq(Ticket)]
                   /\ accepted \in [Ops -> Seq(Witness)]
                   /\ reviewRequired \in BOOLEAN
                   /\ history \in Seq(Event \cup InvalidateEvent)
                   /\ nextSeq \in Nat

PrepareAAt(i, r) == history[i].kind = "prepare"
                   /\ history[i].op = "opA"
                   /\ history[i].snapshot["POLICY"] = r
PublishPolicyAt(i, r, before) == history[i].kind = "publish"
                              /\ history[i].dep = "POLICY"
                              /\ history[i].rev = r
                              /\ history[i].snapshot["POLICY"] = before
RetireAAt(i, r) == history[i].kind = "invalidate"
                /\ history[i].op = "opA"
                /\ history[i].rev = r
                /\ history[i].snapshot["POLICY"] = r
AcceptAAt(i, r) == history[i].kind = "accept"
                 /\ history[i].op = "opA"
                 /\ history[i].snapshot["POLICY"] = r

ReprepareBounded == Len(history) < 6
NoReprepareAfterPolicy == IF Len(history) = 5
                           THEN ~(PrepareAAt(1, 0)
                                  /\ PublishPolicyAt(2, 1, 0)
                                  /\ RetireAAt(3, 1)
                                  /\ PrepareAAt(4, 1)
                                  /\ AcceptAAt(5, 1))
                           ELSE TRUE
ReprepareSafety == ReprepareTypeOK
                  /\ NoCrossScope
                  /\ NoIncompleteDependencyAccept
                  /\ PreparedFresh
                  /\ ReviewVersionBound
                  /\ HistoricalReplay
                  /\ HistoricalReviewReplay
                  /\ (\A op \in Ops : Len(accepted[op]) <= 1)
=============================================================================
