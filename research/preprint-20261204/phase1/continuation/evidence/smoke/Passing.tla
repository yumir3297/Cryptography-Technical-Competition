---- MODULE Passing ----
EXTENDS Naturals

VARIABLE x

Init == x = 0
Next == x' = x
TypeOK == x \in Nat

Spec == Init /\ [][Next]_x

THEOREM Spec => []TypeOK
====
