# Phase 1 acceptance checkpoint

Status is preliminary and evidence-scoped. This file does not certify protocol security.

| Gate | Status | Evidence / reason |
|---|---|---|
| G0 Environment and tool smoke | PASS | Both TLC and Tamarin executed positive and deliberate-failure smoke models. Version, checksum, and distinct result evidence are in ENVIRONMENT.md and evidence/smoke. |
| G1 Baseline reproduction | Partial | Parent-observed focused suite: 37 tests, exit 0, 80.712 s. Exact four-module invocation is recorded in REPRODUCE.md. Full enumeration JSON matched; source map and specifications remain drafts. |
| G2 Literature and fair comparators | Partial | Preliminary AADP, AP2, Zanzibar comparison with equal-boundary counterbaseline. Prior-art coverage and external implementation verification remain incomplete. |
| G3 Graph and property mapping | In progress | Only independent non-protocol TLC smoke artifacts are included here. |
| G4 Tamarin | Partial | Minimal honest trace and context correspondence verified. Full model, update and review reachability and S2–S5 remain outstanding. |
| G5 | Pending | No acceptance evidence recorded. |
| G6 | Pending | No acceptance evidence recorded. |
| G7 | Pending | No acceptance evidence recorded. |
| G8 | Partial | Checkpoint packaging begun; remaining evidence and review are outstanding. |

Unknown and pending results remain open. A toy TLC result is only a tool-path smoke check and does not establish any property of the target protocol.
