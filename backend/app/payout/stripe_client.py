from __future__ import annotations

from dataclasses import dataclass

import stripe

from app.settings import settings


@dataclass(frozen=True)
class StripeTransferResult:
    payout_ref: str


class StripePayoutError(RuntimeError):
    pass


def create_stripe_transfer(amount_cents: int, destination_connected_account_id: str, description: str) -> StripeTransferResult:
    if not settings.stripe_transfer_enabled:
        raise StripePayoutError("Stripe transfers are disabled in settings")
    if not settings.stripe_secret_key:
        raise StripePayoutError("Stripe not configured (missing STRIPE_SECRET_KEY)")
    if not destination_connected_account_id:
        raise StripePayoutError("Missing destination connected account id")

    stripe.api_key = settings.stripe_secret_key

    # Note: this creates a Connect transfer (reward credited to recipient balance).
    # For a full payout-to-bank integration, agencies/users must complete onboarding and provide payout rails.
    transfer = stripe.Transfer.create(
        amount=amount_cents,
        currency=settings.stripe_currency.lower() if settings.stripe_currency else "usd",
        destination=destination_connected_account_id,
        description=description[:255],
    )
    return StripeTransferResult(payout_ref=str(transfer["id"]))

