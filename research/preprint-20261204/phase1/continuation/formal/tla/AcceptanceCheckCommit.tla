------------------------- MODULE AcceptanceCheckCommit -------------------------
EXTENDS AtomicAcceptance

CONSTANT RecheckOnCommit
VARIABLE checked

allVars == <<current, available, log, accepted, nextSeq, checked>>

CheckCommitInit ==
  /\ Init
  /\ checked = [op \in Ops |-> <<>>]

AuthorityStep ==
  /\ ( (\E d \in Deps, v \in Vals : Publish(d,v))
       \/ (\E d \in Deps : Revoke(d) \/ Recover(d))
       \/ (\E op \in Ops, d \in Deps : UnknownRead(op,d)) )
  /\ UNCHANGED checked

Check(op) ==
  /\ accepted[op] = <<>>
  /\ checked[op] = <<>>
  /\ \A d \in Required(op) : available[d]
  /\ checked' = [checked EXCEPT ![op] = <<current>>]
  /\ UNCHANGED vars

Commit(op) ==
  /\ accepted[op] = <<>>
  /\ Len(checked[op]) = 1
  /\ LET snap == checked[op][1]
         witness == [op |-> op, context |-> Context(op), deps |-> Required(op),
                     snapshot |-> snap, seq |-> nextSeq]
     IN /\ RecheckOnCommit =>
              (\A d \in Required(op) : available[d] /\ snap[d] = current[d])
        /\ accepted' = [accepted EXCEPT ![op] = <<witness>>]
        /\ log' = Append(log, [kind |-> "accept", op |-> op,
             dep |-> CHOOSE d \in Deps : TRUE, val |-> 0,
             seq |-> nextSeq, snapshot |-> snap])
  /\ checked' = [checked EXCEPT ![op] = <<>>]
  /\ nextSeq' = nextSeq + 1
  /\ UNCHANGED <<current, available>>

CheckCommitNext ==
  \/ AuthorityStep
  \/ \E op \in Ops : Check(op) \/ Commit(op)

CheckCommitSpec == CheckCommitInit /\ [][CheckCommitNext]_allVars

CheckCommitTypeOK ==
  /\ TypeOK
  /\ checked \in [Ops -> Seq([Deps -> Vals])]
  /\ \A op \in Ops : Len(checked[op]) <= 1

=============================================================================
