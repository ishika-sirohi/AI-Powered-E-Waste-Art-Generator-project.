from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Generation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    prompt: str
    negative_prompt: str = ""

    style: str = "Circuit Collage"
    palette: str = "Neon"
    materials: str = ""

    width: int = 768
    height: int = 768
    seed: int = 0

    provider: str = "offline"
    image_path: str
    thumb_path: str


class Agency(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    code: str = Field(index=True, unique=True)
    name: str

    # How much the user earns per approved redemption
    reward_cents: int = 200

    # Which payout rail the system should use
    payout_provider: str = Field(default="paypal", max_length=20)

    is_active: bool = True


class UserProfile(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    email: str = Field(index=True, unique=True)

    # Optional: required only if an agency uses Stripe payouts
    stripe_connected_account_id: Optional[str] = None

    # For PayPal payouts, we can use either:
    # - this field, or
    # - the redemption `user_email`
    paypal_email: Optional[str] = None


class Redemption(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)

    agency_code: str = Field(index=True)
    user_email: str = Field(index=True)

    # Optional link to the artwork the user generated
    generation_id: Optional[int] = Field(default=None, foreign_key="generation.id", index=True)

    status: str = Field(default="pending", index=True, max_length=20)
    reward_cents: int = 200

    payout_provider: str = Field(default="paypal", max_length=20)
    payout_status: Optional[str] = None
    payout_provider_ref: Optional[str] = None


