#!/usr/bin/env python3
"""Offline synthetic multi-signer comparison of two dependency representations.

This is an invented fixture only.  M1 signs the complete normalized list in
each signer envelope.  M2 signs a typed reference to one complete normalized
root object, with explicit consent.  Both bind the same context, role, signer
identity, and normalized required set.  No target, exploit, malformed input,
or protocol-wire/security claim is modeled.
"""

from __future__ import annotations

import hashlib
import json
from itertools import product
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey


CONTEXT = "synthetic-multisigner-comparison-v1"
ROLE = "ordinary-authority-observer"
SIGNER_COUNTS = (1, 2, 4, 8)
ENTRY_COUNTS = (3, 9, 15, 17, 21)
TRANSFER_MODES = ("cold_shared_once", "cold_per_recipient", "already_cached")
UNKNOWN = object()


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalized_entries(count: int) -> tuple[tuple[str, str], ...]:
    # Names and versions are synthetic and deterministic; all signers receive
    # precisely this same normalized required dependency set.
    return tuple((f"dep-{i:02d}", f"v1-{i:02d}") for i in range(count))


def make_signers(count: int) -> tuple[dict[str, Any], ...]:
    result = []
    for i in range(count):
        key = Ed25519PrivateKey.from_private_bytes(bytes(((i + 1) * 17 + j) % 256 for j in range(32)))
        public = key.public_key().public_bytes_raw()
        result.append({"id": f"signer-{i + 1:02d}", "private": key, "public": public})
    return tuple(result)


def signed_envelope(signer: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    raw = canonical(payload)
    return {"payload": payload, "signature": signer["private"].sign(raw).hex(), "public_key": signer["public"].hex()}


def verify(envelope: dict[str, Any], trusted: dict[str, bytes]) -> None:
    payload = envelope["payload"]
    signer_id = payload["signer_id"]
    public = trusted[signer_id]
    assert envelope["public_key"] == public.hex()
    Ed25519PublicKey.from_public_bytes(public).verify(bytes.fromhex(envelope["signature"]), canonical(payload))


def common_binding(signer_id: str, entries: tuple[tuple[str, str], ...]) -> dict[str, Any]:
    return {"context": CONTEXT, "role": ROLE, "signer_id": signer_id, "required": list(entries)}


def build_fixture(signers: tuple[dict[str, Any], ...], entries: tuple[tuple[str, str], ...]):
    root = {
        "type": "complete-normalized-dependency-root-v1",
        "context": CONTEXT,
        "role": ROLE,
        "consent": "explicit-complete-set",
        "required": list(entries),
    }
    root_bytes = canonical(root)
    root_digest = digest(root_bytes)
    m1, m2 = [], []
    for signer in signers:
        base = common_binding(signer["id"], entries)
        m1.append(signed_envelope(signer, {**base, "type": "full-normalized-list-v1",
                                           "consent": "explicit-complete-set"}))
        # M2 carries the complete list once by typed root rather than
        # repeating it in every signer envelope.
        m2_base = {"context": CONTEXT, "role": ROLE, "signer_id": signer["id"]}
        m2.append(signed_envelope(signer, {**m2_base, "type": "typed-root-reference-v1", "root_digest": root_digest,
                                           "consent": "explicit-complete-set"}))
    return tuple(m1), tuple(m2), root_bytes, root_digest


def oracle(entries: tuple[tuple[str, str], ...], observed: dict[str, object]) -> str:
    values = [observed.get(name, UNKNOWN) for name, _ in entries]
    if any(value is UNKNOWN for value in values):
        return "UNKNOWN"
    return "ACCEPT" if all(value == version for value, (_, version) in zip(values, entries)) else "REJECT"


def evaluate_m1(envelopes, observed, trusted, entries) -> str:
    decoded = []
    for envelope in envelopes:
        verify(envelope, trusted)
        payload = envelope["payload"]
        assert payload["type"] == "full-normalized-list-v1"
        assert tuple(map(tuple, payload["required"])) == entries
        assert payload["context"] == CONTEXT and payload["role"] == ROLE
        assert payload["consent"] == "explicit-complete-set"
        decoded.append(tuple(map(tuple, payload["required"])))
    assert all(item == decoded[0] for item in decoded)
    return oracle(decoded[0], observed)


def evaluate_m2(envelopes, observed, trusted, entries, store) -> tuple[str, int, int]:
    root_digests = []
    for envelope in envelopes:
        verify(envelope, trusted)
        payload = envelope["payload"]
        assert payload["type"] == "typed-root-reference-v1"
        assert payload["context"] == CONTEXT and payload["role"] == ROLE
        assert payload["consent"] == "explicit-complete-set"
        root_digests.append(payload["root_digest"])
    assert all(item == root_digests[0] for item in root_digests)
    root_digest = root_digests[0]
    raw = store.get(root_digest)
    if raw is None:
        return "UNKNOWN", 0, 1
    if digest(raw) != root_digest:
        return "UNKNOWN", 1, 1
    root = json.loads(raw)
    assert canonical(root) == raw
    assert root["type"] == "complete-normalized-dependency-root-v1"
    assert root["context"] == CONTEXT and root["role"] == ROLE
    assert root["consent"] == "explicit-complete-set"
    decoded = tuple(map(tuple, root["required"]))
    assert decoded == entries
    return oracle(decoded, observed), 1, 1


def wire_metrics(m1, m2, root_bytes, mode: str, recipient_count: int) -> dict[str, dict[str, int]]:
    m1_envelope_bytes = sum(len(canonical(e)) for e in m1)
    m2_envelope_bytes = sum(len(canonical(e)) for e in m2)
    root_transfers = {"cold_shared_once": 1, "cold_per_recipient": recipient_count, "already_cached": 0}[mode]
    # Modeled operation counts (not measurements): cold shared has one
    # consolidated verifying receiver; cold per-recipient has N independent
    # receivers. Cached mode keeps one visible in-memory lookup while charging
    # no transfer or hash.
    resolver_reads = {"cold_shared_once": 1, "cold_per_recipient": recipient_count, "already_cached": 1}[mode]
    hashes = {"cold_shared_once": 1, "cold_per_recipient": recipient_count, "already_cached": 0}[mode]
    root_transfer_bytes = root_transfers * len(root_bytes)
    return {
        "M1": {"canonical_wire_bytes": m1_envelope_bytes, "root_transfers": 0, "signatures": recipient_count,
                "hashes": 0, "object_reads": 0},
        "M2": {"canonical_wire_bytes": m2_envelope_bytes + root_transfer_bytes, "root_transfers": root_transfers,
                "signatures": recipient_count, "hashes": hashes, "object_reads": resolver_reads},
    }


def nondominated(rows: list[dict[str, Any]]) -> list[str]:
    # M1/M2 are compared only within the same workload and transfer mode.
    result = []
    for row in rows:
        m = row["metrics"]
        if not any(other["method"] != row["method"] and
                   all(other["metrics"][k] <= m[k] for k in ("canonical_wire_bytes", "signatures", "hashes", "object_reads")) and
                   any(other["metrics"][k] < m[k] for k in ("canonical_wire_bytes", "signatures", "hashes", "object_reads"))
                   for other in rows):
            result.append(row["method"])
    return sorted(result)


def main() -> None:
    grid = []
    for signer_count, entry_count in product(SIGNER_COUNTS, ENTRY_COUNTS):
        entries = normalized_entries(entry_count)
        signers = make_signers(signer_count)
        trusted = {s["id"]: s["public"] for s in signers}
        m1, m2, root_bytes, root_digest = build_fixture(signers, entries)
        full = {name: version for name, version in entries}
        later = {name: (version if i % 2 else version + "-later") for i, (name, version) in enumerate(entries)}
        unavailable = dict(full)
        unavailable[entries[-1][0]] = UNKNOWN
        states = ((full, "ACCEPT"), (later, "REJECT"), (unavailable, "UNKNOWN"))
        store = {root_digest: root_bytes}
        for observed, expected_label in states:
            expected = oracle(entries, observed)
            assert expected == expected_label
            assert evaluate_m1(m1, observed, trusted, entries) == expected
            outcome, _, _ = evaluate_m2(m2, observed, trusted, entries, store)
            assert outcome == expected
        missing = {}
        assert evaluate_m1(m1, full, trusted, entries) == "ACCEPT"
        assert evaluate_m2(m2, full, trusted, entries, missing)[0] == "UNKNOWN"
        for mode in TRANSFER_MODES:
            metrics = wire_metrics(m1, m2, root_bytes, mode, signer_count)
            rows = [{"method": method, "metrics": values} for method, values in metrics.items()]
            grid.append({"signers": signer_count, "entries": entry_count, "mode": mode,
                         "m1_envelope_bytes": sum(len(canonical(e)) for e in m1),
                         "m2_envelope_bytes": sum(len(canonical(e)) for e in m2),
                         "root_bytes": len(root_bytes), "nondominated": nondominated(rows),
                         "metrics": metrics})
    # At every workload, list representation size grows with entries; M2's
    # cold shared root amortizes against M1 at the larger sets.
    assert all(row["metrics"]["M1"]["signatures"] == row["metrics"]["M2"]["signatures"] for row in grid)
    print(json.dumps({"experiment": "multisigner_representation_comparison", "context": CONTEXT,
                      "signer_counts": SIGNER_COUNTS, "entry_counts": ENTRY_COUNTS,
                      "transfer_modes": TRANSFER_MODES, "states": ["all_current", "later", "unavailable"],
                      "oracle_agreement": "PASS", "root_outage": "M2_UNKNOWN_M1_ACCEPT_ON_ALL_CURRENT",
                      "grid": grid}, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
