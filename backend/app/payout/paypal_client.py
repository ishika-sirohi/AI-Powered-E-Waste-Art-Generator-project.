from __future__ import annotations

from dataclasses import dataclass

import requests

from app.settings import settings


@dataclass(frozen=True)
class PayPalPayoutResult:
    payout_ref: str


class PayPalPayoutError(RuntimeError):
    pass


def _paypal_base_url() -> str:
    return "https://api-m.sandbox.paypal.com" if settings.paypal_mode == "sandbox" else "https://api-m.paypal.com"


def create_paypal_payout(amount_cents: int, receiver_email: str, note: str) -> PayPalPayoutResult:
    if not settings.paypal_client_id or not settings.paypal_client_secret:
        raise PayPalPayoutError("PayPal not configured (missing PAYPAL_CLIENT_ID / PAYPAL_CLIENT_SECRET)")
    if not receiver_email:
        raise PayPalPayoutError("Missing receiver email")

    base_url = _paypal_base_url()

    token_resp = requests.post(
        f"{base_url}/v1/oauth2/token",
        data={"grant_type": "client_credentials"},
        auth=(settings.paypal_client_id, settings.paypal_client_secret),
        timeout=30,
    )
    if token_resp.status_code >= 400:
        raise PayPalPayoutError(f"PayPal auth failed: {token_resp.text}")

    access_token = token_resp.json().get("access_token")
    if not access_token:
        raise PayPalPayoutError("PayPal auth response missing access_token")

    amount_value = f"{amount_cents / 100:.2f}"

    payout_payload = {
        "sender_batch_header": {
            "sender_batch_id": f"batch_{amount_cents}_{receiver_email[:8]}",
            "email_subject": "E-Waste Rewards",
            "email_message": note[:500],
        },
        "items": [
            {
                "recipient_type": "EMAIL",
                "amount": {"value": amount_value, "currency": settings.paypal_currency},
                "receiver": receiver_email,
                "note": note[:400],
                "sender_item_id": f"item_{receiver_email}_{amount_cents}",
            }
        ],
    }

    payout_resp = requests.post(
        f"{base_url}/v1/payments/payouts",
        json=payout_payload,
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
        timeout=45,
    )
    if payout_resp.status_code >= 400:
        raise PayPalPayoutError(f"PayPal payout failed: {payout_resp.text}")

    # PayPal returns:
    # { "batch_header": { "payout_batch_id": "..." }, ... }
    batch_header = payout_resp.json().get("batch_header") or {}
    payout_batch_id = batch_header.get("payout_batch_id")
    return PayPalPayoutResult(payout_ref=str(payout_batch_id or payout_resp.json().get("id") or "paypal-payout"))

