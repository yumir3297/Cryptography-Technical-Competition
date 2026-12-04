# Environment and baseline checkpoint

## Findings

- Repository baseline: `57ce184544a5e4f721bf6c716ad99826da548012`; remote `main` was verified at this commit before the isolated worktree was created.
- Platform: macOS 26.5.1, arm64; 16 GiB RAM and 10 cores (reported by the execution environment).
- Python 3.13.16 (`/opt/homebrew/bin/python3.13`); Node 24.11.0; Java 21.0.12.
- `pip check`: the dedicated Python 3.13 research virtual environment reported no broken requirements.
- TLC distribution: TLA+ tools v1.7.4, local JAR size 2,274,532 bytes; SHA-256 `936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`. The release API did not provide a published digest in the evidence inspected; the local hash is recorded, not represented as an upstream-verified digest.
- Independent TLC smoke rerun: passing model exited 0 with 2 generated / 1 distinct state; deliberately false invariant exited 12 with 2 generated / 2 distinct states. Sanitized rerun logs and toy model/config files are in `evidence/smoke/`.
- An initial TLC run encountered an RMI sandbox failure (exit 255); the recorded results above are from the subsequent authorized local rerun. Preserve this distinction when interpreting the logs.
- Baseline focused unittest command: 37 tests, exit 0, 80.712 seconds. Sanitized summary and original captured output are in the sibling `zjj-research-tools/evidence/baseline-unittest.log`.

## Unknown or pending

- Graphviz is absent. The command-line proofs and smoke runs used no graph rendering.
- Do not treat the TLC smoke models as protocol models or as evidence about protocol security.

## Tamarin and Maude

- Tamarin 1.12.0 official arm64 Tahoe bottle SHA-256 `c4174f9f850d31243473d1bc8c04eb20117b28ec5a66276078768b58ef6ee9fd`. The initial transfer was incomplete. The final archive matched the official release API checksum before extraction. [Release](https://github.com/tamarin-prover/tamarin-prover/releases/tag/1.12.0)
- Maude 3.5.1 official macOS arm64 ZIP SHA-256 `95851274f57b3853aab833674e2b770ed800f38fb1f3d03c97dcac56346c13dc` matched the official release API checksum. Both Maude and Tamarin ran from the project-local tool directory. [Release](https://github.com/maude-lang/Maude/releases/tag/Maude3.5.1)
- Both smoke runs returned process exit 0 when the measurement wrapper could read system counters. Tamarin reported `verified` for the existential lemma and `falsified - found trace` for the intentionally false lemma. Both logged successful well-formedness checks and peak RSS 41,271,296 bytes. [Smoke evidence](evidence/smoke/)
