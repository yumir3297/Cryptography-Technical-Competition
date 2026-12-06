------------------- MODULE DependencyLifecycleThreeRevisions -------------------
EXTENDS DependencyLifecycle

VARIABLE step

LifecycleVars == <<vars, step>>

\* A focused positive schedule through existing DependencyLifecycle actions.
\* The schedule proceeds only when the original action is enabled.
ActionAt(n) ==
  CASE n = 0 -> Prepare("opA")
    [] n = 1 -> Accept("opA")
    [] n = 2 -> Complete("opA")
    [] n = 3 -> Evidence("unknown")
    [] n = 4 -> ClaimNew("opA")
    [] n = 5 -> Evidence("active")
    [] n = 6 -> Publish
    [] n = 7 -> Prepare("opB")
    [] n = 8 -> Accept("opB")
    [] n = 9 -> Complete("opB")
    [] n = 10 -> Evidence("unknown")
    [] n = 11 -> Read("opB")
    [] n = 12 -> Evidence("active")
    [] n = 13 -> ClaimNew("opB")
    [] n = 14 -> Publish
    [] n = 15 -> Prepare("opC")
    [] n = 16 -> Accept("opC")
    [] n = 17 -> Fail("opC")
    [] n = 18 -> Complete("opC")
    [] n = 19 -> ClaimNew("opC")
    [] n = 20 -> Retry("opA")
    [] n = 21 -> Retry("opB")
    [] n = 22 -> Retry("opC")
    [] OTHER -> FALSE

LifecycleInit == Init /\ step = 0
LifecycleNext == ActionAt(step) /\ step' = step + 1
LifecycleSpec == LifecycleInit /\ [][LifecycleNext]_LifecycleVars

RetainedPredecessors ==
  /\ frozen["opA"] # None /\ frozen["opB"] # None /\ frozen["opC"] # None
  /\ frozen["opA"][1].values["POLICY"].version = 0
  /\ frozen["opB"][1].values["POLICY"].version = 1
  /\ frozen["opC"][1].values["POLICY"].version = 2
  /\ ver["POLICY"] = 2
  /\ \A o \in Ops : claim[o] = frozen[o] /\ retried[o] /\ receipt[o] = "signed"

ThreeRevisionLifecycle ==
  /\ RetainedPredecessors
  /\ downClaim["opA"]
  /\ claimDownReady["opB"]
  /\ readback["opB"] = <<[commit |-> frozen["opB"], signed |-> TRUE]>>
  /\ failed["opC"]

NoThreeRevisionLifecycle == ~ThreeRevisionLifecycle
=============================================================================
