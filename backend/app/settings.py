from __future__ import annotations

import os

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "AI-Powered E-Waste Art Generator"
    sqlite_path: str = "data/app.db"
    media_dir: str = "data/media"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # --- Monetization / Payout config (Sandbox-ready) ---
    # Provide these values via environment variables. Do NOT commit real secrets.
    agency_admin_token: str = os.getenv("AGENCY_ADMIN_TOKEN", "dev-admin-token")

    stripe_secret_key: str = os.getenv("STRIPE_SECRET_KEY", "")
    stripe_transfer_enabled: bool = os.getenv("STRIPE_TRANSFER_ENABLED", "true").lower() == "true"

    paypal_client_id: str = os.getenv("PAYPAL_CLIENT_ID", "")
    paypal_client_secret: str = os.getenv("PAYPAL_CLIENT_SECRET", "")
    paypal_mode: str = os.getenv("PAYPAL_MODE", "sandbox")  # "sandbox" or "live"
    paypal_currency: str = os.getenv("PAYPAL_CURRENCY", "USD")

    stripe_currency: str = os.getenv("STRIPE_CURRENCY", "usd")


settings = Settings()

