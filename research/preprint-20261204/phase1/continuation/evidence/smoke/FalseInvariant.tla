---- MODULE FalseInvariant ----
EXTENDS Naturals

VARIABLE x

Init == x = 0
Next == x' = x + 1
TypeOK == x = 0

Spec == Init /\ [][Next]_x
====
