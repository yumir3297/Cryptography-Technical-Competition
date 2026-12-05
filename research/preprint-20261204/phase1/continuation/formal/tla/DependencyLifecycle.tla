----------------------- MODULE DependencyLifecycle -----------------------
EXTENDS Naturals, FiniteSets
CONSTANT Ops
VARIABLES ver, status, ticket, frozen, outbox, receipt, claim, rolled, failed, readback, retried, downClaim, downPrepared, claimDownReady
vars == <<ver,status,ticket,frozen,outbox,receipt,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
Keys == {"TASK", "POLICY", "EVIDENCE", "PROFILE"}
\* Same fixed dependency mapping as MediumAcceptance.Required.
Required(o) == IF o = "opA" THEN {"TASK", "POLICY"} ELSE IF o = "opB" THEN {"POLICY", "EVIDENCE"} ELSE Keys
Scope(o) == IF o = "opB" THEN "scopeB" ELSE "scopeA"
None == <<>>
Projection(o) == [d \in Required(o) |-> [version |-> ver[d], status |-> status[d]]]
Record(o) == [op |-> o, scope |-> Scope(o), deps |-> Required(o), values |-> Projection(o)]
Good(o, r) == \A d \in Required(o) : status[d] = "active" /\ r.values[d].version = ver[d]
Init ==
 /\ ver = [d \in Keys |-> 0] /\ status = [d \in Keys |-> "active"]
 /\ ticket = [o \in Ops |-> None] /\ frozen = [o \in Ops |-> None]
 /\ outbox = [o \in Ops |-> "none"] /\ receipt = [o \in Ops |-> "none"]
 /\ claim = [o \in Ops |-> None] /\ readback = [o \in Ops |-> None]
 /\ rolled = [o \in Ops |-> FALSE] /\ failed = [o \in Ops |-> FALSE]
 /\ retried = [o \in Ops |-> FALSE] /\ downClaim = [o \in Ops |-> FALSE]
 /\ downPrepared = [o \in Ops |-> FALSE] /\ claimDownReady = [o \in Ops |-> FALSE]
Publish == /\ ver["POLICY"] < 2 /\ ver' = [ver EXCEPT !["POLICY"] = @ + 1]
 /\ UNCHANGED <<status,ticket,frozen,outbox,receipt,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
Evidence(s) ==
 /\ (status["EVIDENCE"] = "active" /\ s \in {"unknown", "revoked"}) \/ (status["EVIDENCE"] = "unknown" /\ s = "active")
 /\ status' = [status EXCEPT !["EVIDENCE"] = s]
 /\ downPrepared' = [o \in Ops |-> downPrepared[o] \/ (s = "unknown" /\ "EVIDENCE" \in Required(o) /\ ticket[o] # None /\ frozen[o] = None)]
 /\ claimDownReady' = [o \in Ops |-> claimDownReady[o] \/ (s = "unknown" /\ "EVIDENCE" \in Required(o) /\ outbox[o] = "pending" /\ receipt[o] = "signed" /\ Good(o,frozen[o][1]))]
 /\ UNCHANGED <<ver,ticket,frozen,outbox,receipt,claim,rolled,failed,readback,retried,downClaim>>
Prepare(o) == /\ ticket[o] = None /\ \A d \in Required(o) : status[d] = "active"
 /\ ticket' = [ticket EXCEPT ![o] = <<Record(o)>>]
 /\ UNCHANGED <<ver,status,frozen,outbox,receipt,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
CanAccept(o) == ticket[o] # None /\ frozen[o] = None /\ Good(o,ticket[o][1])
Rollback(o) == /\ CanAccept(o) /\ ~rolled[o] /\ rolled' = [rolled EXCEPT ![o] = TRUE]
 /\ UNCHANGED <<ver,status,ticket,frozen,outbox,receipt,claim,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
Accept(o) == /\ CanAccept(o) /\ frozen' = [frozen EXCEPT ![o] = <<Record(o)>>]
 /\ outbox' = [outbox EXCEPT ![o] = "pending"] /\ receipt' = [receipt EXCEPT ![o] = "pending"]
 /\ UNCHANGED <<ver,status,ticket,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
Fail(o) == /\ receipt[o] = "pending" /\ ~failed[o] /\ failed' = [failed EXCEPT ![o] = TRUE]
 /\ UNCHANGED <<ver,status,ticket,frozen,outbox,receipt,claim,rolled,readback,retried,downClaim,downPrepared,claimDownReady>>
Complete(o) == /\ receipt[o] = "pending" /\ receipt' = [receipt EXCEPT ![o] = "signed"]
 /\ UNCHANGED <<ver,status,ticket,frozen,outbox,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
ReadResult(o) == <<[commit |-> frozen[o], signed |-> receipt[o] = "signed"]>>
Read(o) == /\ frozen[o] # None /\ readback[o] # ReadResult(o) /\ readback' = [readback EXCEPT ![o] = ReadResult(o)]
 /\ UNCHANGED <<ver,status,ticket,frozen,outbox,receipt,claim,rolled,failed,retried,downClaim,downPrepared,claimDownReady>>
ClaimNew(o) == /\ outbox[o] = "pending" /\ receipt[o] = "signed" /\ Good(o,frozen[o][1])
 /\ claim' = [claim EXCEPT ![o] = <<Record(o)>>] /\ outbox' = [outbox EXCEPT ![o] = "started"]
 /\ downClaim' = [downClaim EXCEPT ![o] = (status["EVIDENCE"] = "unknown")]
 /\ UNCHANGED <<ver,status,ticket,frozen,receipt,rolled,failed,readback,retried,downPrepared,claimDownReady>>
Retry(o) == /\ outbox[o] = "started" /\ ~retried[o] /\ retried' = [retried EXCEPT ![o] = TRUE]
 /\ UNCHANGED <<ver,status,ticket,frozen,outbox,receipt,claim,rolled,failed,readback,downClaim,downPrepared,claimDownReady>>
Cancel(o) == /\ outbox[o] = "pending" /\ \A d \in Required(o) : status[d] # "unknown"
 /\ (\E d \in Required(o) : (status[d] = "revoked" \/ ver[d] # frozen[o][1].values[d].version))
 /\ outbox' = [outbox EXCEPT ![o] = "canceled"]
 /\ UNCHANGED <<ver,status,ticket,frozen,receipt,claim,rolled,failed,readback,retried,downClaim,downPrepared,claimDownReady>>
Next == Publish \/ (\E s \in {"active","unknown","revoked"} : Evidence(s)) \/ (\E o \in Ops : Prepare(o) \/ Rollback(o) \/ Accept(o) \/ Fail(o) \/ Complete(o) \/ Read(o) \/ ClaimNew(o) \/ Retry(o) \/ Cancel(o))
Spec == Init /\ [][Next]_vars
TypeOK == /\ ver \in [Keys -> 0..2] /\ status \in [Keys -> {"active","unknown","revoked"}]
 /\ outbox \in [Ops -> {"none","pending","started","canceled"}] /\ receipt \in [Ops -> {"none","pending","signed"}]
 /\ rolled \in [Ops -> BOOLEAN] /\ failed \in [Ops -> BOOLEAN] /\ retried \in [Ops -> BOOLEAN]
 /\ downClaim \in [Ops -> BOOLEAN] /\ downPrepared \in [Ops -> BOOLEAN] /\ claimDownReady \in [Ops -> BOOLEAN]
Atomic == \A o \in Ops : ((frozen[o] # None) <=> (outbox[o] # "none")) /\ ((frozen[o] # None) <=> (receipt[o] # "none"))
CompleteDependencies == \A o \in Ops : \A r \in {ticket[o], frozen[o], claim[o]} : r # None => /\ r[1].op = o /\ r[1].scope = Scope(o) /\ r[1].deps = Required(o) /\ DOMAIN r[1].values = Required(o)
ReadSafe == \A o \in Ops : readback[o] # None => readback[o][1].commit = frozen[o]
ClaimSafe == \A o \in Ops : (claim[o] = None => ~retried[o] /\ outbox[o] # "started") /\ (claim[o] # None => /\ claim[o] = frozen[o] /\ receipt[o] = "signed" /\ outbox[o] = "started")
TransitionSafety == \A o \in Ops :
 /\ (frozen[o] = None /\ frozen'[o] # None) => /\ ticket[o] # None /\ (\A d \in Required(o) : status[d] = "active" /\ ticket[o][1].values[d].version = ver[d]) /\ frozen'[o] = ticket[o]
 /\ (claim[o] = None /\ claim'[o] # None) => /\ receipt[o] = "signed" /\ (\A d \in Required(o) : status[d] = "active" /\ frozen[o][1].values[d].version = ver[d]) /\ claim'[o] = frozen[o]
 /\ frozen[o] # None => frozen'[o] = frozen[o]
 /\ ticket[o] # None => ticket'[o] = ticket[o]
 /\ claim[o] # None => claim'[o] = claim[o]
Safety == [][TransitionSafety]_vars
NoJointWitness == ~(/\ downClaim["opA"] /\ downPrepared["opB"] /\ frozen["opB"] # None /\ frozen["opA"] # None)
NoClaimRecoveryWitness == ~(/\ downClaim["opA"] /\ claimDownReady["opB"] /\ claim["opB"] # None /\ retried["opB"])
=============================================================================
