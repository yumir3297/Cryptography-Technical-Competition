#!/usr/bin/env python3
"""Inventory Basis.deps versus normal authenticated message body.deps.

This is a read-only measurement of fresh local fixtures.  It deliberately
prints only dependency namespaces and ROLE suffixes; identifiers, key ids,
message refs, signatures, and generated operation values never appear.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from collections import Counter
from pathlib import Path

RESEARCH_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(RESEARCH_ROOT))

from competition.profiles.authorization_seed import initialize  # noqa: E402
from competition.support.wire import canonical, raw, strict_verify  # noqa: E402


PAY_MODES = ("CLEAR", "FLAG", "INSUFFICIENT")
PROFILES = ("PAY-1", "IND-DEMO-1", "MED-DEMO-1")


def dep_category(dep: dict[str, object]) -> str:
    """Return a non-identifying category, retaining only a ROLE's role."""
    namespace = dep["namespace"]
    if namespace == "ROLE":
        key = dep["key"]
        return f"ROLE:{key[-1]}"
    return str(namespace)


def categories(deps: list[dict[str, object]]) -> Counter[str]:
    return Counter(dep_category(dep) for dep in deps)


def fmt_counts(counts: Counter[str]) -> str:
    return ",".join(f"{name}={counts[name]}" for name in sorted(counts)) or "none"


def fmt_delta(basis: Counter[str], body: Counter[str]) -> str:
    """Exact category-count delta: body minus Basis, or Basis-only negative."""
    names = sorted(set(basis) | set(body))
    parts = []
    for name in names:
        delta = body[name] - basis[name]
        if delta:
            parts.append(f"{name}{delta:+d}")
    return ",".join(parts) or "none"


def exact_delta(basis: list[dict[str, object]], body: list[dict[str, object]]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """Compute exact canonical dependency difference before category grouping."""
    basis_by_wire = {canonical(dep): dep for dep in basis}
    body_by_wire = {canonical(dep): dep for dep in body}
    missing = [basis_by_wire[key] for key in sorted(set(basis_by_wire) - set(body_by_wire))]
    extra = [body_by_wire[key] for key in sorted(set(body_by_wire) - set(basis_by_wire))]
    return missing, extra


def signed_messages(run, profile: str, op: dict[str, object]):
    """Yield normal signed messages and verify each against its enrolled actor."""
    actors = run.actors[profile]
    by_identity = {(actor.name, actor.kid): actor for actor in actors.values()}

    messages = [(label, message) for label, message in op.items()
                if isinstance(message, dict) and {"protected", "body", "sig"} <= set(message)]
    messages.extend(("review", review) for review in op.get("reviews", []))
    for label, message in messages:
        if not isinstance(message, dict) or not {"protected", "body", "sig"} <= set(message):
            continue
        protected = message["protected"]
        body = message["body"]
        actor = by_identity[(protected["issuer"], protected["kid"])]
        strict_verify(actor.pub, raw(message["sig"], 64),
                      canonical(["ZJJ-SIG-v1", protected, body]))
        yield label, protected["type"], protected["issuer"], protected["kid"], body["deps"]


def role_name(run, profile: str, issuer: str, kid: str) -> str:
    return next(alias for alias, actor in run.actors[profile].items()
                if actor.name == issuer and actor.kid == kid)


def measure(run, profile: str, mode: str) -> None:
    op = run.operations[profile]
    basis_deps = op["basis"]["value"]["deps"]
    basis = categories(basis_deps)
    print(f"fixture mode={mode} profile={profile} basis_total={sum(basis.values())} "
          f"basis_categories={fmt_counts(basis)}")
    for label, message_type, issuer, kid, deps in signed_messages(run, profile, op):
        body = categories(deps)
        missing, extra = exact_delta(basis_deps, deps)
        missing_categories = categories(missing)
        extra_categories = categories(extra)
        print(f"message={label} type={message_type} role={role_name(run, profile, issuer, kid)} "
              f"authenticated=PASS body_total={sum(body.values())} "
              f"body_categories={fmt_counts(body)} exact_equal={'PASS' if not missing and not extra else 'NO'} "
              f"missing_categories={fmt_counts(missing_categories)} extra_categories={fmt_counts(extra_categories)} "
              f"delta_body_minus_basis={fmt_delta(basis, body)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pay-mode", choices=PAY_MODES, action="append",
                        help="PAY seed variation; default is all three normal modes")
    args = parser.parse_args()
    modes = tuple(args.pay_mode or PAY_MODES)
    for mode in modes:
        with tempfile.TemporaryDirectory(prefix="projection-inventory-") as folder:
            run = initialize(Path(folder), pay_mode=mode)
            try:
                for profile in PROFILES:
                    measure(run, profile, mode)
            finally:
                run.close()


if __name__ == "__main__":
    main()
