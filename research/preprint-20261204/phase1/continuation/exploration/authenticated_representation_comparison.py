#!/usr/bin/env python3
"""Offline invented-fixture comparison of signed dependency representations."""
import hashlib
import json
from itertools import product
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

NODES = {"alpha": (), "beta": ("gamma",), "gamma": ()}
EXPECTED = {"alpha": "a1", "beta": "b1", "gamma": "g1"}
KEY = Ed25519PrivateKey.from_private_bytes(bytes(range(1, 33)))
PUB = KEY.public_key().public_bytes_raw()
TRUSTED_PUB = PUB
UNKNOWN = object()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
def sha(data): return hashlib.sha256(data).hexdigest()
def envelope(payload):
    raw = canonical(payload)
    return {"payload": payload, "signature": KEY.sign(raw).hex(), "public_key": PUB.hex()}
def verify(env):
    Ed25519PublicKey.from_public_bytes(TRUSTED_PUB).verify(bytes.fromhex(env["signature"]), canonical(env["payload"]))

# M1: exact signed authority-derived list. M2: signed typed root naming one
# complete set object, resolved from a store that may lack the object.
source = {"type": "authority-source-v1", "deps": sorted(EXPECTED.items())}
m1 = envelope({"type": "full-dependencies-v1", "authority_source": sha(canonical(source)), "deps": source["deps"]})
complete = {"type": "complete-dependency-set-v1", "consent": "all-reachable", "entries": sorted(EXPECTED.items()), "graph": sorted((n, list(ch)) for n, ch in NODES.items())}
complete_bytes = canonical(complete)
m2 = envelope({"type": "dependency-set-reference-v1", "authority_source": sha(canonical(source)), "complete_set_digest": sha(complete_bytes)})
store = {sha(complete_bytes): complete_bytes}

def oracle(observed):
    # Event-level tri-state rule: unavailable required read dominates mismatches.
    required = [observed.get(name, UNKNOWN) for name, _ in source["deps"]]
    if any(value is UNKNOWN for value in required): return "UNKNOWN"
    return "ACCEPT" if all(value == ver for value, (_, ver) in zip(required, source["deps"])) else "REJECT"
def evaluate(entries, observed):
    values = [observed.get(name, UNKNOWN) for name, _ in entries]
    if any(value is UNKNOWN for value in values): return "UNKNOWN"
    return "ACCEPT" if all(value == ver for value, (_, ver) in zip(values, entries)) else "REJECT"

def check_m1(observed):
    verify(m1)
    assert m1["payload"]["deps"] == source["deps"]
    return evaluate(m1["payload"]["deps"], observed)
def check_m2(observed, object_store):
    verify(m2)
    raw = object_store.get(m2["payload"]["complete_set_digest"])
    if raw is None: return "UNKNOWN"
    if sha(raw) != m2["payload"]["complete_set_digest"]: return "UNKNOWN"
    obj = json.loads(raw)
    if canonical(obj) != raw or raw != complete_bytes: return "UNKNOWN"
    return evaluate(obj["entries"], observed)

def main():
    states = [dict(zip(EXPECTED, vals)) for vals in product(*[(UNKNOWN, v, "later") for v in EXPECTED.values()])]
    assert all(check_m1(s) == oracle(s) and check_m2(s, store) == oracle(s) for s in states)
    missing = dict(store); missing.clear()
    assert check_m2({n:v for n,v in EXPECTED.items()}, missing) == "UNKNOWN"
    projection = {"alpha", "beta"}
    print(f"states={len(states)}; oracle_agreement=PASS; fixture_objects={len(EXPECTED)}")
    print(f"canonical_envelope_bytes_m1={len(canonical(m1))}; m2={len(canonical(m2))}")
    print(f"one_time_complete_object_bytes={len(complete_bytes)}; signatures=64 bytes each")
    print(f"same_availability_gamma_unknown: m1={check_m1({'alpha':'a1','beta':'b1','gamma':UNKNOWN})}; m2={check_m2({'alpha':'a1','beta':'b1','gamma':UNKNOWN},store)}")
    print(f"complete_root_object_absent={check_m2({n:v for n,v in EXPECTED.items()},missing)} (UNKNOWN)")
    print(f"projection_scope_difference={sorted(set(EXPECTED)-projection)} (set comparison only)")
    print("work_counts_per_check: M1 signature_verifications=1, listed_entries=3; M2 signature_verifications=1, object_hashes=1, listed_entries=3")
    print("fidelity_conditions: same trusted signer policy; canonicalization/domain separation; authority-derived complete closure and explicit consent; stable identity/version semantics; fail-closed unknown handling; cycle and freshness rules; no omitted authorization-relevant metadata")
    print("oracle_note: oracle shares invented fixture source data; it independently evaluates the intended source event against observed state, not a target implementation.")
if __name__ == "__main__": main()
