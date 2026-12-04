# Toy dependency list comparison

`dependency_commitments.py` compares two invented representations over `root -> {alpha, beta}` and `beta -> gamma`:

- **Path resolved:** root's two direct references are listed, then the same verifier recursively expands dependencies.
- **Flattened:** all three reachable object names and expected version labels are listed.

Both encodings use the same eligibility predicate: recursively expand the listed names, then require every resulting object to be available at its fixture expected version. No hashes or cryptographic commitments are modeled. The experiment compares list shapes under a shared predicate; it does not independently validate two commitment mechanisms.

Each of the three objects is independently assigned one of: unavailable, its own expected version, or an ordinary later version. This yields 27 states. Exactly one state is fully current and is accepted by both. The three single-object unavailable cases and three single-object version-change cases are denied by both after recomputing eligibility. Observed outcome disagreements: 0.

Run from the repository root:

```bash
python3.13 research/preprint-20261204/phase1/continuation/exploration/dependency_commitments.py
```

This finite generic fixture assumes deterministic dependency expansion, no cycles, known expected labels, and fail-closed handling of unavailable objects. It does not model signatures, authenticated references, dynamic publication ordering, concurrency, policy semantics, implementation behavior, or the target protocol. No equivalence to ZJJ or protocol security claim is made. No exploit, attack trace, or mutant is included.
