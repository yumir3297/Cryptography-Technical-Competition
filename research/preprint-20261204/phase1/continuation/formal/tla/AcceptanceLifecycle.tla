------------------------- MODULE AcceptanceLifecycle -------------------------
EXTENDS Naturals

CONSTANT Ops
VARIABLES revision, authority, ticket, frozen, outbox, receipt, claim,
          rolledBack, receiptFailed, readBack, claimRetry
vars == <<revision, authority, ticket, frozen, outbox, receipt, claim,
          rolledBack, receiptFailed, readBack, claimRetry>>

NoRecord == <<>>
Statuses == {"active", "unknown", "revoked"}
ReceiptStates == {"none", "pending", "signed"}
DispatchStates == {"none", "pending", "started", "canceled"}
Commit(rev) == <<[revision |-> rev, authorityAtCommit |-> "active"]>>
Claim(rev) == <<[commitRevision |-> rev, observedRevision |-> rev, authorityAtClaim |-> "active"]>>
ReadResult(op) == <<[commit |-> frozen[op], signed |-> receipt[op] = "signed"]>>

Init ==
  /\ revision = 1
  /\ authority = "active"
  /\ ticket = [op \in Ops |-> 0]
  /\ frozen = [op \in Ops |-> NoRecord]
  /\ outbox = [op \in Ops |-> "none"]
  /\ receipt = [op \in Ops |-> "none"]
  /\ claim = [op \in Ops |-> NoRecord]
  /\ rolledBack = [op \in Ops |-> FALSE]
  /\ receiptFailed = [op \in Ops |-> FALSE]
  /\ readBack = [op \in Ops |-> NoRecord]
  /\ claimRetry = [op \in Ops |-> FALSE]

Publish ==
  /\ authority = "active" /\ revision = 1
  /\ revision' = 2
  /\ UNCHANGED <<authority, ticket, frozen, outbox, receipt, claim,
                 rolledBack, receiptFailed, readBack, claimRetry>>

SetAuthority(state) ==
  /\ (authority = "active" /\ state \in {"unknown", "revoked"})
     \/ (authority = "unknown" /\ state = "active")
  /\ authority' = state
  /\ UNCHANGED <<revision, ticket, frozen, outbox, receipt, claim,
                 rolledBack, receiptFailed, readBack, claimRetry>>

Prepare(op) ==
  /\ authority = "active" /\ frozen[op] = NoRecord /\ ticket[op] = 0
  /\ ticket' = [ticket EXCEPT ![op] = revision]
  /\ UNCHANGED <<revision, authority, frozen, outbox, receipt, claim,
                 rolledBack, receiptFailed, readBack, claimRetry>>

CanAccept(op) ==
  /\ authority = "active" /\ ticket[op] = revision /\ frozen[op] = NoRecord

RollbackBeforeCommit(op) ==
  /\ CanAccept(op) /\ ~rolledBack[op]
  /\ rolledBack' = [rolledBack EXCEPT ![op] = TRUE]
  /\ UNCHANGED <<revision, authority, ticket, frozen, outbox, receipt, claim,
                 receiptFailed, readBack, claimRetry>>

Accept(op) ==
  /\ CanAccept(op)
  /\ frozen' = [frozen EXCEPT ![op] = Commit(revision)]
  /\ outbox' = [outbox EXCEPT ![op] = "pending"]
  /\ receipt' = [receipt EXCEPT ![op] = "pending"]
  /\ UNCHANGED <<revision, authority, ticket, claim, rolledBack,
                 receiptFailed, readBack, claimRetry>>

ReceiptFailure(op) ==
  /\ receipt[op] = "pending" /\ ~receiptFailed[op]
  /\ receiptFailed' = [receiptFailed EXCEPT ![op] = TRUE]
  /\ UNCHANGED <<revision, authority, ticket, frozen, outbox, receipt, claim,
                 rolledBack, readBack, claimRetry>>

CompleteReceipt(op) ==
  /\ receipt[op] = "pending"
  /\ receipt' = [receipt EXCEPT ![op] = "signed"]
  /\ UNCHANGED <<revision, authority, ticket, frozen, outbox, claim,
                 rolledBack, receiptFailed, readBack, claimRetry>>

RetryOrRead(op) ==
  /\ frozen[op] # NoRecord
  /\ readBack[op] # ReadResult(op)
  /\ readBack' = [readBack EXCEPT ![op] = ReadResult(op)]
  /\ UNCHANGED <<revision, authority, ticket, frozen, outbox, receipt, claim,
                 rolledBack, receiptFailed, claimRetry>>

ClaimNew(op) ==
  /\ outbox[op] = "pending" /\ receipt[op] = "signed"
  /\ authority = "active" /\ frozen[op][1].revision = revision
  /\ outbox' = [outbox EXCEPT ![op] = "started"]
  /\ claim' = [claim EXCEPT ![op] = Claim(revision)]
  /\ UNCHANGED <<revision, authority, ticket, frozen, receipt,
                 rolledBack, receiptFailed, readBack, claimRetry>>

RetryClaim(op) ==
  /\ outbox[op] = "started" /\ ~claimRetry[op]
  /\ claimRetry' = [claimRetry EXCEPT ![op] = TRUE]
  /\ UNCHANGED <<revision, authority, ticket, frozen, outbox, receipt, claim,
                 rolledBack, receiptFailed, readBack>>

CancelKnownInvalid(op) ==
  /\ outbox[op] = "pending"
  /\ authority = "revoked" \/ (authority = "active" /\ frozen[op][1].revision # revision)
  /\ outbox' = [outbox EXCEPT ![op] = "canceled"]
  /\ UNCHANGED <<revision, authority, ticket, frozen, receipt, claim,
                 rolledBack, receiptFailed, readBack, claimRetry>>

Next ==
  \/ Publish
  \/ \E s \in Statuses : SetAuthority(s)
  \/ \E op \in Ops : Prepare(op) \/ RollbackBeforeCommit(op) \/ Accept(op)
       \/ ReceiptFailure(op) \/ CompleteReceipt(op) \/ RetryOrRead(op)
       \/ ClaimNew(op) \/ RetryClaim(op) \/ CancelKnownInvalid(op)

Spec == Init /\ [][Next]_vars

TypeOK ==
  /\ revision \in {1, 2} /\ authority \in Statuses
  /\ ticket \in [Ops -> 0..2]
  /\ frozen \in [Ops -> ({NoRecord} \cup {Commit(r) : r \in {1, 2}})]
  /\ outbox \in [Ops -> DispatchStates] /\ receipt \in [Ops -> ReceiptStates]
  /\ claim \in [Ops -> ({NoRecord} \cup {Claim(r) : r \in {1, 2}})]
  /\ rolledBack \in [Ops -> BOOLEAN] /\ receiptFailed \in [Ops -> BOOLEAN]
  /\ readBack \in [Ops -> ({NoRecord} \cup {<<[commit |-> Commit(r), signed |-> signed]>> : r \in {1, 2}, signed \in BOOLEAN})]
  /\ claimRetry \in [Ops -> BOOLEAN]

AtomicCommitAndOutbox == \A op \in Ops :
  /\ (frozen[op] # NoRecord) <=> (outbox[op] # "none")
  /\ (frozen[op] # NoRecord) <=> (receipt[op] # "none")

ReadBackPreservesCommit == \A op \in Ops :
  readBack[op] # NoRecord => readBack[op][1].commit = frozen[op]

ClaimUsesReceiptAndCheckedCommit == \A op \in Ops :
  IF claim[op] = NoRecord THEN ~claimRetry[op] /\ outbox[op] # "started"
  ELSE /\ receipt[op] = "signed" /\ outbox[op] = "started"
       /\ claim[op] = Claim(frozen[op][1].revision)

FreshCommitChecksAuthority ==
  \A op \in Ops :
    (frozen[op] = NoRecord /\ frozen'[op] # NoRecord) =>
       authority = "active" /\ frozen'[op][1].revision = revision

FreshClaimChecksAuthority ==
  \A op \in Ops :
    (claim[op] = NoRecord /\ claim'[op] # NoRecord) =>
       authority = "active" /\ frozen[op][1].revision = revision

FreezePersists ==
  \A op \in Ops : frozen[op] # NoRecord => frozen'[op] = frozen[op]

FrozenTimeSafety == [][FreshCommitChecksAuthority /\ FreshClaimChecksAuthority /\ FreezePersists]_vars

NoRollbackWitness == ~\E op \in Ops :
  rolledBack[op] /\ frozen[op] = NoRecord /\ outbox[op] = "none"

NoReceiptRecoveryWitness == ~\E op \in Ops :
  receiptFailed[op] /\ receipt[op] = "signed" /\ outbox[op] = "started" /\ claimRetry[op]

NoWithdrawnClaimWitness == ~\E op \in Ops :
  authority = "revoked" /\ outbox[op] = "canceled" /\ claim[op] = NoRecord

=============================================================================
