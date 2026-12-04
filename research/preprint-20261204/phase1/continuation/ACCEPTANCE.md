# Phase 1 acceptance checkpoint

Status is preliminary and evidence-scoped. This file does not certify protocol security.

| Gate | Status | Evidence / reason |
|---|---|---|
| G0 Environment and tool smoke | PASS | Both TLC and Tamarin executed positive and deliberate-failure smoke models. Version, checksum, and distinct result evidence are in ENVIRONMENT.md and evidence/smoke. |
| G1 Baseline reproduction | PASS | Byte-identical model result; 37 prescribed tests and 19 additional sign, clock and receipt tests passed. Scope frozen in BASELINE_AUDIT, SOURCE_MAP, THREAT_MODEL and PROPERTY_SPEC. |
| G2 Literature and fair comparators | PASS | Pinned AADP and AP2 specifications plus Zanzibar and three classic primary sources. Counterbaseline and comparison boundaries recorded. External implementation replay remains G7. |
| G3 Graph and property mapping | PASS | Typed JSON and DOT, field-to-predicate mapping, explicit S0–S7 conditions, and independent static review of normal, update-ordering and nonmatching paths. Dynamic coverage remains G4–G7. |
| G4 Tamarin | Partial | Minimal honest trace and context correspondence verified. New direct-chain derivation check and authority-state witness searches did not finish. See formal/tamarin/G4_ATTEMPTS.md. Full S1–S5 and update/review reachability remain outstanding. |
| G5 TLC | Partial | Small state abstraction exhausted: 400,593 generated, 44,409 distinct, depth 6. Full lifecycle, coverage witnesses, medium and non-atomic comparator outstanding. |
| G6 Structural exploration | Partial | Reviewed PAY dependency projections and ran a 27-state generic list-shape comparison. No source-faithful minimality or equivalence established. |
| G7 Implementation and external comparison | Partial | 37 existing regression tests passed under G1. New independent oracle and expanded scenario matrix missing. |
| G8 | Partial | Checkpoint packaging begun; remaining evidence and review are outstanding. |

Unknown and pending results remain open. A toy TLC result is only a tool-path smoke check and does not establish any property of the target protocol.
