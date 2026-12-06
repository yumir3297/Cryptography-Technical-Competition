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
from ap2.sdk.receipt_wrapper import ReceiptClient
from ap2.sdk.payment_mandate_chain import PaymentMandateChain
from ap2.sdk.sdjwt import compute_sd_hash, parse_token
from ap2.sdk.utils import compute_sha256_b64url
from cryptography.hazmat.primitives.asymmetric import ec
from jwcrypto.jwk import JWK


from ap2_checkout_positive import _fresh_key, _cnf, _checkout_jwt


def main() -> None:
    merchant_key = _fresh_key("merchant-positive")
    processor_key = _fresh_key("processor-positive")
    processor_public_key = JWK.from_json(processor_key.export_public())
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

    receipts = ReceiptClient()
    checkout_ref = compute_sd_hash(parse_token(closed_checkout.rsplit("~~", 1)[-1]))
    payment_ref = compute_sd_hash(parse_token(closed_payment.rsplit("~~", 1)[-1]))
    checkout_receipt = receipts.create_checkout_receipt("merchant.invalid", checkout_ref, "synthetic-order")
    payment_receipt = receipts.create_payment_receipt(payment_chain.closed_mandate, payment_ref)
    signed_checkout = create_jwt({"alg": "ES256"}, checkout_receipt.model_dump(), merchant_key)
    signed_payment = create_jwt({"alg": "ES256"}, payment_receipt.model_dump(), processor_key)
    assert merchant_public_key.export_public() != processor_public_key.export_public()
    archive = {checkout_ref: closed_checkout, payment_ref: closed_payment}
    def retained(ref):
        token = archive.get(ref)
        return token is not None and compute_sd_hash(parse_token(token.rsplit("~~", 1)[-1])) == ref
    check = receipts.verify_receipt(signed_checkout, merchant_public_key, retained, False)
    pay = receipts.verify_receipt(signed_payment, processor_public_key, retained, True)
    assert not checkout_violations and not payment_violations
    assert checkout_payload.get("id") == "checkout-positive-1"
    assert checkout_chain.closed_mandate.checkout_jwt == checkout_jwt
    assert checkout_chain.closed_mandate.checkout_hash == checkout_hash
    assert payment_chain.closed_mandate.transaction_id == checkout_hash
    assert check == {"verified": True} and pay == {"verified": True}
    assert verify_jwt(signed_checkout, merchant_public_key)["reference"] == checkout_ref
    assert verify_jwt(signed_payment, processor_public_key)["reference"] == payment_ref
    assert checkout_ref == compute_sha256_b64url(parse_token(closed_checkout.rsplit("~~", 1)[-1]).sd_jwt)
    assert payment_ref == compute_sha256_b64url(parse_token(closed_payment.rsplit("~~", 1)[-1]).sd_jwt)
    original = archive.pop(payment_ref)
    missing = receipts.verify_receipt(signed_payment, processor_public_key, retained, True)
    assert missing["error"] == "receipt_reference_not_found_in_store"
    archive[payment_ref] = original
    assert receipts.verify_receipt(signed_payment, processor_public_key, retained, True) == {"verified": True}
    print(json.dumps({"restore_verified": True, "distinct_issuer_keys": True, "ok": True, "mandates_verified": True, "exact_checkout_jwt_binding": True, "receipt_envelopes_and_reference_callbacks_verified": True, "reference_hashes_independently_checked": True, "complete_bundle": "verified", "missing_retained_original": "evidence incomplete"}, sort_keys=True))


if __name__ == "__main__":
    main()
