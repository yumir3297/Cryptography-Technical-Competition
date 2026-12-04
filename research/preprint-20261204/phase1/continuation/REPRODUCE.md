# Reproduction notes

Run from the repository root. The baseline focused suite was invoked with the four-module command below; its captured output is in `zjj-research-tools/evidence/baseline-unittest.log`.

```bash
../zjj-research-tools/venv/bin/python -m unittest -v \
  competition.tests.test_common_authorization competition.tests.test_pay_authorization_adapter \
  competition.tests.test_scene_authorization_adapter competition.tests.test_w_acceptance_races
```

Observed baseline result: 37 tests, exit 0, 80.712 seconds.

TLC was run against the independent toy smoke models (not protocol models). From `zjj-research-tools/`:

```bash
java -cp tla2tools.jar tlc2.TLC -config ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/Passing.cfg ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/Passing.tla
java -cp tla2tools.jar tlc2.TLC -config ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/FalseInvariant.cfg ../zjj-relation-research/research/preprint-20261204/phase1/continuation/evidence/smoke/FalseInvariant.tla
```

Expected observed outcomes: passing toy exits 0 with 1 distinct state; false invariant reports a violation and exits 12 with 2 distinct states. Rerun logs are retained under `continuation/evidence/smoke/`. The initial sandbox RMI failure (exit 255) is historical setup evidence; it is not the final model-check result.

Official tool references specified by the taskbook: [TLA+ releases](https://github.com/tlaplus/tlaplus/releases), [TLA+ command-line use](https://github.com/tlaplus/tlaplus/blob/master/USE.md), and [Tamarin installation manual](https://tamarin-prover.com/manual/master/book/002_installation.html). The recorded local JAR digest is not claimed as a published upstream checksum.


With the verified Tamarin and Maude directories on PATH, run from the repository root.

```bash
smoke=research/preprint-20261204/phase1/continuation/evidence/smoke
tamarin-prover --prove +RTS -N2 -RTS "$smoke/exists_trace.spthy"
tamarin-prover --prove +RTS -N2 -RTS "$smoke/false_assertion.spthy"
```

Require summaries `exists_trace (exists-trace): verified` and `intentionally_false (all-traces): falsified`, respectively. Both return exit 0.
