"""Offline AP2 positive sample: merchant checkout bound to payment mandate.

This uses only fresh synthetic P-256 keys and the pinned AP2 Python SDK.  It
prints machine-readable JSON and deliberately omits tokens, keys, and other
secrets from the result.
"""

from __future__ import annotations

import json
from typing import Any

from ap2.sdk.checkout_mandate_chain import CheckoutMandateChain
from ap2.sdk.generated.checkout_mandate import CheckoutMandate
from ap2.sdk.generated.open_checkout_mandate import OpenCheckoutMandate
from ap2.sdk.generated.open_payment_mandate import (
    AmountRange,
    OpenPaymentMandate,
    PaymentReference,
)
from ap2.sdk.generated.payment_mandate import PaymentMandate
from ap2.sdk.generated.types.amount import Amount
from ap2.sdk.generated.types.checkout import Checkout, Status
from ap2.sdk.generated.types.item import Item
from ap2.sdk.generated.types.line_item import LineItem
from ap2.sdk.generated.types.link import Link
from ap2.sdk.generated.types.merchant import Merchant
from ap2.sdk.generated.types.payment_instrument import PaymentInstrument
from ap2.sdk.generated.types.total import Total
from ap2.sdk.jwt_helper import create_jwt, verify_jwt
from ap2.sdk.mandate import MandateClient
from ap2.sdk.payment_mandate_chain import PaymentMandateChain
from ap2.sdk.sdjwt import compute_sd_hash, parse_token
from ap2.sdk.utils import compute_sha256_b64url
from cryptography.hazmat.primitives.asymmetric import ec
from jwcrypto.jwk import JWK


def _fresh_key(kid: str) -> JWK:
    key = JWK.from_pyca(ec.generate_private_key(ec.SECP256R1()))
    data = json.loads(key.export())
    data["kid"] = kid
    return JWK.from_json(json.dumps(data))


def _cnf(public_key: JWK) -> dict[str, Any]:
    return {"jwk": json.loads(public_key.export_public())}


def _checkout_jwt(merchant_key: JWK) -> tuple[str, Merchant]:
    merchant = Merchant(id="merchant-positive", name="Synthetic Books")
    line_item = LineItem(
        id="line-1",
        item=Item(id="book-1", title="AP2 Sample Book", price=1250),
        quantity=1,
        totals=[
            Total(type="subtotal", amount=1250),
            Total(type="total", amount=1250),
        ],
    )
    checkout = Checkout(
        id="checkout-positive-1",
        merchant=merchant,
        line_items=[line_item],
        status=Status.incomplete,
        currency="USD",
        totals=[
            Total(type="subtotal", amount=1250),
            Total(type="total", amount=1250),
        ],
        links=[
            Link(type="privacy_policy", url="https://merchant.invalid/privacy"),
            Link(type="terms_of_service", url="https://merchant.invalid/terms"),
        ],
    )
    token = create_jwt(
        header={"alg": "ES256", "typ": "JWT", "kid": "merchant-positive"},
        payload=json.loads(checkout.model_dump_json(exclude_none=True)),
        private_key=merchant_key,
    )
    return token, merchant


def main() -> None:
    merchant_key = _fresh_key("merchant-positive")
    user_key = _fresh_key("user-positive")
    agent_key = _fresh_key("agent-positive")
    user_public_key = JWK.from_json(user_key.export_public())
    merchant_public_key = JWK.from_json(merchant_key.export_public())
    client = MandateClient()

    checkout_jwt, merchant = _checkout_jwt(merchant_key)
    checkout_payload = verify_jwt(checkout_jwt, merchant_public_key)
    # AP2 hashes the exact UTF-8 bytes of the compact checkout JWT.
    checkout_hash = compute_sha256_b64url(checkout_jwt)

    open_checkout = client.create(
        payloads=[OpenCheckoutMandate(constraints=[], cnf=_cnf(agent_key))],
        issuer_key=user_key,
    )
    open_checkout_hash = compute_sd_hash(parse_token(open_checkout))
    closed_checkout = client.present(
        holder_key=agent_key,
        mandate_token=open_checkout,
        payloads=[
            CheckoutMandate(
                checkout_jwt=checkout_jwt,
                checkout_hash=checkout_hash,
            )
        ],
        aud="merchant",
        nonce="checkout-positive-nonce",
    )
    checkout_payloads = client.verify(
        token=closed_checkout,
        key_or_provider=lambda _token: user_public_key,
        expected_aud="merchant",
        expected_nonce="checkout-positive-nonce",
    )
    checkout_chain = CheckoutMandateChain.parse(checkout_payloads)
    checkout_violations = checkout_chain.verify(
        expected_checkout_hash=checkout_hash,
        checkout_jwt=checkout_jwt,
    )

    open_payment = client.create(
        payloads=[
            OpenPaymentMandate(
                constraints=[
                    AmountRange(currency="USD", min=1250, max=1250),
                    PaymentReference(
                        conditional_transaction_id=open_checkout_hash
                    ),
                ],
                cnf=_cnf(agent_key),
            )
        ],
        issuer_key=user_key,
    )
    closed_payment = client.present(
        holder_key=agent_key,
        mandate_token=open_payment,
        payloads=[
            PaymentMandate(
                transaction_id=checkout_hash,
                payee=merchant,
                payment_amount=Amount(amount=1250, currency="USD"),
                payment_instrument=PaymentInstrument(id="synthetic-card", type="credit"),
            )
        ],
        aud="credential-provider",
        nonce=checkout_hash,
    )
    payment_payloads = client.verify(
        token=closed_payment,
        key_or_provider=lambda _token: user_public_key,
        expected_aud="credential-provider",
        expected_nonce=checkout_hash,
    )
    payment_chain = PaymentMandateChain.parse(payment_payloads)
    payment_violations = payment_chain.verify(
        expected_transaction_id=checkout_hash,
        expected_open_checkout_hash=open_checkout_hash,
    )

    observations = {
        "merchant_jwt_signature_verified": bool(checkout_payload.get("id") == "checkout-positive-1"),
        "checkout_hash_is_sha256_base64url_of_exact_jwt": checkout_hash == compute_sha256_b64url(checkout_jwt),
        "open_checkout_reference_is_sdk_sd_hash": open_checkout_hash == compute_sd_hash(parse_token(open_checkout)),
        "checkout_and_open_reference_are_distinct": checkout_hash != open_checkout_hash,
        "checkout_chain_holder_binding_verified": not checkout_violations,
        "payment_chain_holder_binding_verified": not payment_violations,
        "payment_transaction_id_equals_checkout_hash": payment_chain.closed_mandate.transaction_id == checkout_hash,
        "checkout_chain_violations": checkout_violations,
        "payment_chain_violations": payment_violations,
    }
    print(json.dumps({"ok": all(v is True for k, v in observations.items() if isinstance(v, bool)), "observations": observations}, sort_keys=True))


if __name__ == "__main__":
    main()
