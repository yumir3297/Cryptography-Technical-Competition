# Phase 1 acceptance checkpoint

Status is preliminary and evidence-scoped. This file does not certify protocol security.

| Gate | Status | Evidence / reason |
|---|---|---|
| G0 Environment and tool smoke | PASS | Both TLC and Tamarin executed positive and deliberate-failure smoke models. Version, checksum, and distinct result evidence are in ENVIRONMENT.md and evidence/smoke. |
| G1 Baseline reproduction | PASS | Byte-identical model result; 37 prescribed tests and 19 additional sign, clock and receipt tests passed. Scope frozen in BASELINE_AUDIT, SOURCE_MAP, THREAT_MODEL and PROPERTY_SPEC. |
| G2 Literature and fair comparators | PASS | Pinned AADP and AP2 specifications plus Zanzibar and three classic primary sources. Counterbaseline and comparison boundaries recorded. External implementation replay remains G7. |
| G3 Graph and property mapping | PASS | Typed JSON and DOT, field-to-predicate mapping, explicit S0–S7 conditions, and independent static review of normal, update-ordering and nonmatching paths. Dynamic coverage remains G4–G7. |
| G4 Tamarin | Partial | Both review branches are reachable in the private honest-chain slice and the revised slice with implementation-aligned message references. Guard provenance and exact typed message-body issuance in both branches, minimal signing, finite currentness and availability lemmas also verified. Public-network full-chain and S1–S5 remain unresolved. See formal/tamarin/G4_ATTEMPTS.md. |
| G5 TLC | Partial | Small coverage rerun and bounded Medium search completed. Medium reached 512,424 distinct states. Three named schedules reached. Two serialized ROLE-publication schedules and one same-ledger POLICY history passed in CommonW fixtures. Same-operation retirement and reprepare reaches acceptance under the updated POLICY in a separate bounded model. Full lifecycle and non-atomic comparison remain outstanding. |
| G6 Structural exploration | Partial | Exact Basis projection inventory and two authenticated offline direct-versus-root experiments complete. The multi-signer grid gives a conditional byte and object-read tradeoff. PAY Basis-only replacement is non-equivalent for explicit dependency consent. All 1,024 retention subsets were enumerated in a finite synthetic observability corpus. Protocol-semantic relation search and candidate equivalence remain unresolved. |
| G7 Implementation and external comparison | Partial | Twenty positive ROLE order samples, eight additional lifecycle and operational-failure controls, and three external source mappings. Normal freeze differential passed for all three profiles; independently derived dependency sets and review purposes matched in three PAY modes, two IND routes and one MED case. Seven selected native AADP and AP2 controls and one reconstructed AP2 exact-checkout positive control passed. The expanded differential matrix and the originally mapped external cases remain incomplete. |
| G8 Delivery verification | Partial | Report, gate audit, manifest and unified reproduction runner available. All 28 registered checks passed across three batches. Full automated execution and complete evidence for G4–G7 remain outstanding. |

Unknown and pending results remain open. A toy TLC result is only a tool-path smoke check and does not establish any property of the target protocol.
