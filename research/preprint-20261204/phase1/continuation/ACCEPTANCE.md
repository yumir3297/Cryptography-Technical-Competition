# Phase 1 acceptance checkpoint

Status is preliminary and evidence-scoped. This file does not certify protocol security.

| Gate | Status | Evidence / reason |
|---|---|---|
| G0 Environment and tool smoke | PASS | Both TLC and Tamarin executed positive and deliberate-failure smoke models. Version, checksum, and distinct result evidence are in ENVIRONMENT.md and evidence/smoke. |
| G1 Baseline reproduction | Partial | Focused frozen-baseline suite: 37 tests, exit 0, 80.712 s. Exact four-module invocation is recorded in REPRODUCE.md. Full enumeration JSON matched; source map and specifications remain drafts. |
| G2 Literature and fair comparators | Partial | Preliminary AADP, AP2, Zanzibar comparison with equal-boundary counterbaseline. Prior-art coverage and external implementation verification remain incomplete. |
| G3 Graph and property mapping | Partial | S0–S7 draft, static source map and partial typed graph; independent trace-to-source mapping remains incomplete. |
| G4 Tamarin | Partial | Minimal honest trace and context correspondence verified. Full model, update and review reachability and S2–S5 remain outstanding. |
| G5 TLC | Partial | Small state abstraction exhausted: 400,593 generated, 44,409 distinct, depth 6. Full lifecycle, coverage witnesses, medium and non-atomic comparator outstanding. |
| G6 Structural exploration | Partial | Reviewed PAY dependency projections and ran a 27-state generic list-shape comparison. No source-faithful minimality or equivalence established. |
| G7 Implementation and external comparison | Partial | 37 existing regression tests passed under G1. New independent oracle and expanded scenario matrix missing. |
| G8 | Partial | Checkpoint packaging begun; remaining evidence and review are outstanding. |

Unknown and pending results remain open. A toy TLC result is only a tool-path smoke check and does not establish any property of the target protocol.
