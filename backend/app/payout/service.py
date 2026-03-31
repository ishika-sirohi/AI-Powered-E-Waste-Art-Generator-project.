from __future__ import annotations

from dataclasses import dataclass

from app.models import Agency, Redemption, UserProfile
from app.payout.paypal_client import PayPalPayoutError, create_paypal_payout
from app.payout.stripe_client import StripePayoutError, create_stripe_transfer


@dataclass(frozen=True)
class PayoutAttemptResult:
    status: str
    payout_ref: str | None
    error: str | None


def attempt_payout(agency: Agency, redemption: Redemption, user_profile: UserProfile | None) -> PayoutAttemptResult:
    provider = (agency.payout_provider or "").lower()

    amount_cents = redemption.reward_cents
    note = f"E-Waste Rewards redemption #{redemption.id} ({agency.name})"

    try:
        if provider == "paypal":
            receiver_email = redemption.user_email
            result = create_paypal_payout(amount_cents=amount_cents, receiver_email=receiver_email, note=note)
            return PayoutAttemptResult(status="payout_initiated", payout_ref=result.payout_ref, error=None)

        if provider == "stripe":
            if user_profile is None:
                raise StripePayoutError("User profile missing for Stripe payout")
            result = create_stripe_transfer(
                amount_cents=amount_cents,
                destination_connected_account_id=user_profile.stripe_connected_account_id or "",
                description=note,
            )
            return PayoutAttemptResult(status="transfer_initiated", payout_ref=result.payout_ref, error=None)

        return PayoutAttemptResult(status="unsupported_provider", payout_ref=None, error=f"Unknown provider: {provider}")
    except (PayPalPayoutError, StripePayoutError) as e:
        return PayoutAttemptResult(status="payout_failed", payout_ref=None, error=str(e))
    except Exception as e:  # defensive: keep app usable
        return PayoutAttemptResult(status="payout_failed", payout_ref=None, error=f"Unexpected error: {e}")

